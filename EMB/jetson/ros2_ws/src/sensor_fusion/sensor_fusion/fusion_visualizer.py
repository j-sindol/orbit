import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import Float32MultiArray
from cv_bridge import CvBridge
import cv2
import math
import message_filters

class FusionVisualizer(Node):
    def __init__(self):
        super().__init__('fusion_visualizer')
        self.bridge = CvBridge()
        
        # 파라미터 설정
        self.declare_parameters(namespace='', parameters=[
            ('camera_fov', 58.0),
            ('img_width', 640),
            ('sync_slop', 0.2)
        ])

        self.camera_fov = self.get_parameter('camera_fov').value
        self.img_width = self.get_parameter('img_width').value
        self.sync_slop = self.get_parameter('sync_slop').value
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            depth=10
        )
        
        # 3개의 토픽 동기화 구독
        self.image_sub = message_filters.Subscriber(
            self, 
            Image, 
            '/camera/image_raw',
            qos_profile=qos_profile,
        )
        self.vision_sub = message_filters.Subscriber(
            self, 
            Float32MultiArray, 
            '/tracking/results',
            qos_profile=qos_profile,
        )
        self.scan_sub = message_filters.Subscriber(
            self, 
            LaserScan, 
            '/filtered_scan',
            qos_profile=qos_profile,
        )

        self.ts = message_filters.ApproximateTimeSynchronizer(
            [self.image_sub, self.vision_sub, self.scan_sub], 
            queue_size=10, 
            slop=self.sync_slop,
            allow_headerless=True
        )

        self.ts.registerCallback(self.visualize_callback)

        self.get_logger().info(f"🎨 Visualizer Ready: FOV {self.camera_fov}, Width {self.img_width}")

    def visualize_callback(self, img_msg, vision_msg, scan_msg):
        cv_img = self.bridge.imgmsg_to_cv2(img_msg, "bgr8")
        fov_rad = math.radians(self.camera_fov)

        # 1. 라이다 포인트 투영 (초록색 점)
        for i, dist in enumerate(scan_msg.ranges):
            if dist == float('inf') or dist <= 0.1: continue
            
            angle = scan_msg.angle_min + (i * scan_msg.angle_increment)
            # 라이다 각도가 카메라 FOV 내에 있는지 확인
            if abs(math.degrees(angle)) < (fov_rad / 2):
                # 각도를 픽셀 좌표로 역산
                # 정면이 0도, 좌측이 +, 우측이 - 기준
                px = int((width / 2) - (angle * width / math.radians(fov_rad)))
                # 모든 라이다 포인트를 이미지 상단(예: y=100) 라인에 투영
                cv2.circle(cv_img, (px, 80), 2, (0, 255, 0), -1)

        # 2. 비전 BBox 및 매칭 예상 선 그리기
        v_data = vision_msg.data
        for i in range(0, len(v_data), 5):
            x1, y1, x2, y2 = map(int, v_data[i+1:i+5])
            cx = int((x1 + x2) / 2)
            
            # 객체 BBox 그리기 (파란색)
            cv2.rectangle(cv_img, (x1, y1), (x2, y2), (255, 0, 0), 2)
            # 중앙 수직선 (이 선 근처에 초록색 점들이 모여야 매칭 성공)
            cv2.line(cv_img, (cx, 0), (cx, 480), (255, 255, 0), 1)
            cv2.putText(cv_img, f"ID: {int(v_data[i])} | Dist: {dist:.2f}m", (int(x1), int(y1) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow("Sensor Fusion Debug View", cv_img)
        cv2.waitKey(1)

def main(args=None):
    rclpy.init(args=args)
    node = FusionVisualizer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()