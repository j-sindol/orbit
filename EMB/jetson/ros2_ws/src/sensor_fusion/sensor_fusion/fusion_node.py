import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import LaserScan
# 우리가 만든 커스텀 메시지 임포트
from my_robot_interfaces.msg import TargetObject 
from std_msgs.msg import Float32MultiArray
import message_filters
import math
from sensor_fusion.fusion_utils import FusionUtils

class FusionNode(Node):
    def __init__(self):
        super().__init__('fusion_node')
        
        # 파라미터 선언
        self.declare_parameters(
            namespace='',
            parameters=[
                ('camera_fov', 62.2),
                ('img_width', 640),
                ('match_threshold', 0.15),
                ('dist_threshold', 0.25),
                ('min_cluster_size', 3),
                ('sync_slop', 0.1)
            ]
        )
        
        self.camera_fov = self.get_parameter('camera_fov').value
        self.img_width = self.get_parameter('img_width').value
        self.match_threshold = self.get_parameter('match_threshold').value
        self.dist_threshold = self.get_parameter('dist_threshold').value
        self.min_cluster_size = self.get_parameter('min_cluster_size').value
        self.sync_slop = self.get_parameter('sync_slop').value

        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT, 
            depth=10
        )
        
        # 구독 설정
        self.vision_sub = message_filters.Subscriber(
            self, 
            Float32MultiArray, 
            '/tracking/results', 
            qos_profile=qos_profile
        )        
        self.scan_sub = message_filters.Subscriber(
            self, 
            LaserScan, 
            '/filtered_scan', 
            qos_profile=qos_profile
        )

        # 시간 동기화
        self.ts = message_filters.ApproximateTimeSynchronizer(
            [self.vision_sub, self.scan_sub], 
            10, 
            self.sync_slop,
            allow_headerless=True,
        )
        self.ts.registerCallback(self.fusion_callback)

        self.target_pub = self.create_publisher(
            TargetObject, 
            '/final_target', 
            qos_profile=qos_profile
        )

    def fusion_callback(self, vision_msg, scan_msg):
        # 1. 라이다 클러스터 추출
        clusters = FusionUtils.extract_clusters(
            scan_msg, 
            self.dist_threshold, 
            self.min_cluster_size,
        )
        
        v_data = vision_msg.data
        target_msg = TargetObject()

        if not v_data or len(v_data) == 0:
            self.publish_empty_target(target_msg)
            return

        try:
            # 가장 낮은 ID를 가진 객체의 인덱스(target_idx) 찾기
            ids = [v_data[i] for i in range(0, len(v_data), 5)]
            min_id_index = ids.index(min(ids))
            target_idx = min_id_index * 5  # 실제 v_data 내의 시작 인덱스
            
            # 가장 낮은 ID 객체의 데이터 추출
            obj_id = v_data[target_idx]
            cx = (v_data[target_idx+1] + v_data[target_idx+3]) / 2.0
            
            # 비전 각도 계산
            cam_angle = FusionUtils.pixel_to_angle(
                cx, 
                self.img_width, 
                self.camera_fov,
            )

            best_match = None
            min_diff = float('inf')
            final_angle = 0.0
            
            # 2. 라이다 클러스터와 매칭 (가장 가까운 각도 찾기)
            for cluster in clusters:
                # 라이다 기준(뒤=0)을 카메라 기준(앞=0)으로 변환 및 정규화
                raw_angle = cluster['angle']
                corrected_angle = self.normalize_angle(raw_angle - math.pi)

                diff = abs(cam_angle - corrected_angle)
                
                if diff < self.match_threshold and diff < min_diff:
                    min_diff = diff
                    best_match = cluster
                    final_angle = corrected_angle
            
            # 3. 결과 발행
            if best_match:
                target_msg.distance = float(best_match['dist'])
                target_msg.angle_deg = -final_angle
                target_msg.detected = 1.0
                self.get_logger().info(f"🎯 ID {int(obj_id)} 매칭 성공: {target_msg.distance:.2f}m")
            else:
                target_msg.distance = 0.0
                target_msg.angle_deg = cam_angle
                target_msg.detected = 0.0
                self.get_logger().warn(f"⚠️ ID {int(obj_id)} 매칭 실패: 차이 {math.degrees(min_diff):.1f}도")

            self.target_pub.publish(target_msg)
        
        except (ValueError, IndexError) as e:
            self.get_logger().warn(f"ID 처리 중 예외 발생 (객체 일시 소실 등): {e}")
            self.publish_empty_target(target_msg)
            return

    def normalize_angle(self, angle):
        while angle < -math.pi: angle += 2 * math.pi
        while angle > math.pi: angle -= 2 * math.pi
        return angle

    def publish_empty_target(self, target_msg):
        target_msg.distance = 0.0
        target_msg.angle_deg = 0.0
        target_msg.detected = 0.0
        self.target_pub.publish(target_msg)

def main():
    rclpy.init()
    node = FusionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()