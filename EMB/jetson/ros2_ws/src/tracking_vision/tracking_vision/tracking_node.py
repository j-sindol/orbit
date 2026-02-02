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

        package_share_dir = get_package_share_directory('tracking_vision')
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

    def image_callback(self, msg):
        
        # self.get_logger().info("🔵 [DEBUG] Image received! Start inference...")
        tracking_results = []
        package_share_dir = get_package_share_directory('tracking_vision')
        custom_tracker_path = os.path.join(package_share_dir, 'config', 'custom_botsort.yaml')
        min_w = self.get_parameter('min_bbox_width').value
        min_h = self.get_parameter('min_bbox_height').value
        
        try:
            # self.get_logger().info("⏳ [AI] Starting Inference...")
            
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            # AI 엔진 실행
            tracking_results = self.tracker.process_frame(
                frame,
                tracker=custom_tracker_path, # 이 경로를 전달!
                conf=self.get_parameter('conf_threshold').value,
                iou=self.get_parameter('iou_threshold').value,
                classes=[0]
            )

            data_to_send = []
            for item in tracking_results:
                if item['class'] != 0:
                    continue

                cls_id = item['class']
                conf = item['confidence']

                obj_id = float(item['id'])
                x1, y1, x2, y2 = map(float, item['bbox'])
                
                # bbox 사이즈로 filtering
                width = x2 - x1
                height = y2 - y1

                if width < min_w or height < min_h:
                    continue

                data_to_send.extend([obj_id, x1, y1, x2, y2])
                
                self.get_logger().info(f"🎯 [DETECTED] ID: {obj_id} | BBox: {[x1, y1, x2, y2]}")

            out_msg = Float32MultiArray()
            out_msg.data = data_to_send
            self.data_pub.publish(out_msg)
    
        except Exception as e:
            self.get_logger().error(f"❌ [ERROR] Callback failed: {e}")
        
        # 결과 로깅
        if tracking_results:
            for item in tracking_results:
                self.get_logger().info(f"ID: {item['id']} | Box: {item['bbox']}")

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
