import os
import cv2
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from .inference_engine import YoloTracker
from ament_index_python.packages import get_package_share_directory
from std_msgs.msg import Float32MultiArray
import numpy as np

class TrackingNode(Node):
    def __init__(self):
        super().__init__('tracking_node')

        # QoS 프로필 정의
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            depth=10
        )

        # Subscription 생성
        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            qos_profile
        )

        # Publish
        self.data_pub = self.create_publisher(
            Float32MultiArray, 
            '/tracking/results', 
            qos_profile
        )
        
        self.bridge = CvBridge()
        
        package_share_dir = get_package_share_directory('tracking_vision')
        
        self.declare_parameter('model_path', 'models/yolov8n.engine')
        self.declare_parameter('conf_threshold', 0.3)
        self.declare_parameter('iou_threshold', 0.45)
        self.declare_parameter('track_high_thresh', 0.3)
        self.declare_parameter('track_buffer', 60)
        self.declare_parameter('match_thresh', 0.7)

        self.declare_parameter('min_bbox_width', 30.0)
        self.declare_parameter('min_bbox_height', 60.0)

        model_rel_path = self.get_parameter('model_path').value
        full_model_path = os.path.join(package_share_dir, model_rel_path)
        
        # 엔진 로드
        self.get_logger().info(f"Loading model from: {full_model_path}")
        self.tracker = YoloTracker(
            model_path=full_model_path,
            tracker_type='botsort.yaml',
            device='0',
            half=True
        )

        self.target_id = None            # 현재 추적 중인 객체의 YOLO ID
        self.target_hist_fixed = None    # 처음 잡았을 때의 '절대 기준' 히스토그램 (변하지 않음)
        self.target_hist_moving = None   # 실시간으로 업데이트되는 '상대 기준' 히스토그램
        self.alpha = 0.05                # 히스토그램
        
        self.lock_on_dist_thresh = 3.0

    def get_hist(self, img):
        """HSV 색 공간에서 HS 히스토그램 추출"""
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        # H(색상): 18구간, S(채도): 25구간으로 나누어 계산 (연산량 최소화)
        hist = cv2.calcHist([hsv], [0, 1], None, [18, 25], [0, 180, 0, 256])
        cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
        return hist

    def image_callback(self, msg):
        tracking_results = []
        package_share_dir = get_package_share_directory('tracking_vision')
        custom_tracker_path = os.path.join(package_share_dir, 'config', 'custom_botsort.yaml')
        
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            tracking_results = self.tracker.process_frame(
                frame,
                tracker=custom_tracker_path,
                conf=self.get_parameter('conf_threshold').value,
                iou=self.get_parameter('iou_threshold').value,
                classes=[0]
            )

            data_to_send = []
            for item in tracking_results:
                if item['class'] != 0: continue

                obj_id = float(item['id'])
                x1, y1, x2, y2 = map(float, item['bbox'])
                
                roi = frame[int(y1):int(y2), int(x1):int(x2)]
                if roi.size == 0: continue
                current_hist = self.get_hist(roi)

                similarity = 0.0
                
                # 1. 처음 객체를 잡았을 때 (락온)
                if self.target_id is None:
                    self.target_id = obj_id
                    # [하이브리드] 고정 기준과 이동 기준 모두 초기화
                    self.target_hist_fixed = current_hist.copy() # 원본 사진 기준 (불변)
                    self.target_hist_moving = current_hist.copy() # 실시간 갱신 기준
                    similarity = 1.0
                    self.get_logger().info(f"🔒 Target Locked! ID: {obj_id}")
                
                # 2. 모든 객체에 대해 유사도 계산 (ID가 달라도 내 주인인지 확인)
                else:
                    # [하이브리드 계산] 사진 기준(30%) + 실시간 기준(70%) 섞어서 비교
                    sim_fixed = cv2.compareHist(self.target_hist_fixed, current_hist, cv2.HISTCMP_CORREL)
                    sim_moving = cv2.compareHist(self.target_hist_moving, current_hist, cv2.HISTCMP_CORREL)
                    
                    similarity = (sim_fixed * 0.3) + (sim_moving * 0.7)

                    # 내 타겟 ID와 일치하거나, ID가 바뀌었어도 유사도가 높으면 주인으로 인정
                    if obj_id == self.target_id or similarity > 0.5:
                        # ID가 바뀌었다면 갱신 (나갔다 들어온 경우 대응)
                        if self.target_id != obj_id:
                            self.get_logger().info(f"🔄 ID Recovered: {self.target_id} -> {obj_id}")
                            self.target_id = obj_id

                        # 유사도가 어느 정도 높을 때만 실시간 히스토그램 서서히 업데이트 (환경 변화 대응)
                        if similarity > 0.6:
                            # [지수 이동 평균] 95% 기존 기억 + 5% 새로운 모습
                            self.target_hist_moving = cv2.addWeighted(
                                self.target_hist_moving, 0.95, 
                                current_hist, 0.05, 0
                            )
                
                data_to_send.extend([obj_id, x1, y1, x2, y2, similarity])

            out_msg = Float32MultiArray()
            out_msg.data = data_to_send
            self.data_pub.publish(out_msg)
    
        except Exception as e:
            self.get_logger().error(f"❌ [ERROR] Callback failed: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = TrackingNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
