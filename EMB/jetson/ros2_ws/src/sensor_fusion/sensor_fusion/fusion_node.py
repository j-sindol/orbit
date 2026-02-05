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
                ('match_threshold', 0.15),  # 비전-라이다 매칭 임계값 (rad)
                ('dist_threshold', 0.25),   # 클러스터링 거리 (m)
                ('min_cluster_size', 3),
                ('sync_slop', 0.1),
                ('lost_timeout_sec', 0.3),     # 객체 소실 유지 시간 (300ms)
                ('continuity_dist_thresh', 0.3), # 연속성 판단 거리 차이 (m)
                ('continuity_angle_thresh', 0.15) # 연속성 판단 각도 차이 (rad)
            ]
        )
        
        self.camera_fov = self.get_parameter('camera_fov').value
        self.img_width = self.get_parameter('img_width').value
        self.match_threshold = self.get_parameter('match_threshold').value
        self.dist_threshold = self.get_parameter('dist_threshold').value
        self.min_cluster_size = self.get_parameter('min_cluster_size').value
        self.sync_slop = self.get_parameter('sync_slop').value
        self.timeout_sec = self.get_parameter('lost_timeout_sec').value

        self.last_target_info = { # 마지막으로 잡았던 객체에 대한 정보
            'angle': 0.0,
            'dist': 0.0, 
            'point_count': 0,
            'time': self.get_clock().now(),
        }
        self.ever_detected = False # 이전에 객체 검출 여부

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
        current_time = self.get_clock().now()
        target_msg = TargetObject()
        
        if v_data and len(v_data) > 0: # 현재 카메라 안에 객체가 존재
            try:
                # 가장 낮은 ID를 가진 객체의 인덱스(target_idx) 찾기
                ids = [v_data[i] for i in range(0, len(v_data), 5)]
                min_id_index = ids.index(min(ids))
                target_idx = min_id_index * 5  # 실제 v_data 내의 시작 인덱스
                
                # target_idx = 0
                # Cosine Similarity를 계산해서 구한 객체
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
                self.handle_continuity_tracking(clusters, target_msg, current_time)
        
        else: # 객체를 놓침
            self.handle_continuity_tracking(clusters, target_msg, current_time)

    def handle_continuity_tracking(self, clusters, target_msg, current_time):
        """라이다 데이터를 활용해 소실된 타겟의 Angle과 Distance를 추적"""
        time_diff = (current_time - self.last_target_info['time']).nanoseconds / 1e9
        
        if self.ever_detected and time_diff <= self.timeout_sec:
            best_cont_match = None
            min_score = float('inf')

            for cluster in clusters:
                c_angle = self.normalize_angle(cluster['angle'] - math.pi)
                c_dist = cluster['dist']
                
                angle_diff = abs(c_angle - self.last_target_info['angle']) # 라이더 밖의 cluster들과 angle, dist 차이를 통해 같은 객체인지 판단
                dist_diff = abs(c_dist - self.last_target_info['dist'])

                # 연속성 임계값 검증
                if angle_diff < self.get_parameter('continuity_angle_thresh').value and \
                   (self.last_target_info['dist'] == 0.0 or dist_diff < self.get_parameter('continuity_dist_thresh').value):
                    
                    score = angle_diff + dist_diff # diff가 가장 작은 cluster 검출 -> 카메라로 검출했던 객체와 동일한 것으로 가정
                    if score < min_score:
                        min_score = score
                        best_cont_match = {'angle': c_angle, 'dist': c_dist, 'count': len(cluster['points'])}

            if best_cont_match:
                # 라이다 클러스터로 연속 추적 성공
                target_msg.angle_deg = best_cont_match['angle']
                target_msg.distance = float(best_cont_match['dist'])
                self.update_last_target(best_cont_match['angle'], best_cont_match['dist'], best_cont_match['count'], current_time)
            else:
                # 클러스터도 놓침: 마지막 각도/거리 고정 유지
                target_msg.angle_deg = self.last_target_info['angle']
                target_msg.distance = self.last_target_info['dist']
        else:
            # 타임아웃 혹은 초기 상태 -> 모든 값 0.0
            target_msg.angle_deg = 0.0
            target_msg.distance = 0.0
            self.last_target_info['angle'] = 0.0
            self.last_target_info['dist'] = 0.0

        target_msg.detected = 0.0
        self.target_pub.publish(target_msg)

    def update_last_target(self, angle, dist, count, time):
        self.last_target_info.update({'angle': angle, 'dist': dist, 'point_count': count, 'time': time})
        self.ever_detected = True

    def normalize_angle(self, angle):
        while angle < -math.pi: angle += 2 * math.pi
        while angle > math.pi: angle -= 2 * math.pi
        return angle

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