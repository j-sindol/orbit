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

        self.locked_target_id = None
        

    def fusion_callback(self, vision_msg, scan_msg):
        # 1. 라이다 클러스터 추출
        clusters = FusionUtils.extract_clusters(
            scan_msg, 
            self.dist_threshold, 
            self.min_cluster_size
        )
        
        v_data = vision_msg.data
        current_time = self.get_clock().now()
        target_msg = TargetObject()
        
        # [로직 1] 비전 데이터가 있고, 6개씩 묶음일 때
        if v_data and len(v_data) >= 6:
            ids = [v_data[i] for i in range(0, len(v_data), 6)]
            similarities = [v_data[i+5] for i in range(0, len(v_data), 6)]

            # [수정] 현재 감지된 객체 중 유사도가 가장 높은 타겟 찾기 (Re-Identification)
            best_sim_val = max(similarities) if similarities else 0.0
            best_sim_idx = similarities.index(best_sim_val) if similarities else -1

            # [수정] 1. 타겟이 아예 없거나, 2. 기존 타겟보다 유사도가 높은 대상이 나타나면 타겟 갱신
            # 임계값 0.4를 넘는 대상이 있다면 그놈을 주인공으로 삼음
            if best_sim_val >= 0.4:
                new_target_id = ids[best_sim_idx]
                if self.locked_target_id != new_target_id:
                    self.get_logger().info(f"🔄 타겟 ID 변경: {self.locked_target_id} -> {new_target_id} (유사도: {best_sim_val:.2f})")
                    self.locked_target_id = new_target_id

            # 내 타겟(방금 업데이트된 타겟 포함)이 화면에 있는가?
            if self.locked_target_id is not None and self.locked_target_id in ids:
                idx = ids.index(self.locked_target_id)
                
                # [로직 2] 유사도 확인
                if similarities[idx] >= 0.4:
                    # 유사도 높음 -> 정상 매칭 진행
                    target_idx = idx * 6
                    cx = (v_data[target_idx+1] + v_data[target_idx+3]) / 2.0
                    cam_angle = FusionUtils.pixel_to_angle(cx, self.img_width, self.camera_fov)

                    best_match = None
                    min_diff = float('inf')
                    for cluster in clusters:
                        corrected_angle = self.normalize_angle(cluster['angle'] - math.pi)
                        diff = abs(cam_angle - corrected_angle)
                        if diff < self.match_threshold and diff < min_diff:
                            min_diff = diff
                            best_match = cluster
                    
                    if best_match:
                        target_msg.distance = float(best_match['dist'])
                        target_msg.angle_deg = -self.normalize_angle(best_match['angle'] - math.pi)
                        target_msg.detected = 1.0
                        p_count = len(best_match.get('points', []))
                        self.update_last_target(target_msg.angle_deg, target_msg.distance, p_count, current_time)
                        self.target_pub.publish(target_msg)
                        return # 매칭 성공 시 종료
                else:
                    self.get_logger().warn(f"🚫 유사도 낮음({similarities[idx]:.2f}): 주인 아님")

        # [로직 3] 위에서 return 안 되면 실행
        self.handle_continuity_tracking(clusters, target_msg, current_time)

    def handle_continuity_tracking(self, clusters, target_msg, current_time):
        time_diff = (current_time - self.last_target_info['time']).nanoseconds / 1e9
        
        if self.ever_detected and time_diff <= self.timeout_sec:
            best_cont_match = None
            min_score = float('inf')

            for cluster in clusters:
                c_angle = self.normalize_angle(cluster['angle'] - math.pi)
                c_dist = cluster['dist']
                angle_diff = abs(c_angle - self.last_target_info['angle'])
                dist_diff = abs(c_dist - self.last_target_info['dist'])

                if angle_diff < self.get_parameter('continuity_angle_thresh').value and \
                   (self.last_target_info['dist'] == 0.0 or dist_diff < self.get_parameter('continuity_dist_thresh').value):
                    
                    score = angle_diff + dist_diff
                    if score < min_score:
                        min_score = score
                        # [가장 중요한 수정 지점] 여기서 'points'를 직접 len() 하면 터짐!
                        p_count = len(cluster.get('points', []))
                        best_cont_match = {'angle': c_angle, 'dist': c_dist, 'count': p_count}

            if best_cont_match:
                target_msg.angle_deg = best_cont_match['angle']
                target_msg.distance = float(best_cont_match['dist'])
                target_msg.detected = 1.0 # 추적 유지를 위해 1.0 권장
                self.update_last_target(best_cont_match['angle'], best_cont_match['dist'], best_cont_match['count'], current_time)
            else:
                target_msg.detected = 0.0
        else:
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