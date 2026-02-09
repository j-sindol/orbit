#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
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
        
        self.declare_parameters(
            namespace='',
            parameters=[
                ('camera_fov', 58.0),
                ('img_width', 640),
                ('sync_slop', 0.2)
            ]
        )

        self.camera_fov = self.get_parameter('camera_fov').value
        self.img_width = self.get_parameter('img_width').value
        self.sync_slop = self.get_parameter('sync_slop').value
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            depth=10
        )
        
        self.image_sub = message_filters.Subscriber(
            self, 
            Image, 
            '/camera/image_raw', 
            qos_profile=qos_profile
        )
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

        self.ts = message_filters.ApproximateTimeSynchronizer(
            [self.image_sub, self.vision_sub, self.scan_sub], 
            queue_size=10, 
            slop=self.sync_slop, 
            allow_headerless=True
        )
        self.ts.registerCallback(self.visualize_callback)
        
        self.get_logger().info("🎨 Visualizer Node Initialized!")
        self.get_logger().info(f"⚙️ Config: FOV={self.camera_fov}, Width={self.img_width}")

    def visualize_callback(self, img_msg, vision_msg, scan_msg):
        try:
            cv_img = self.bridge.imgmsg_to_cv2(img_msg, "bgr8")
            
            # 1. 라이다 포인트 투영 시각화
            half_fov_rad = math.radians(self.camera_fov / 2.0)
            for i, dist in enumerate(scan_msg.ranges):
                if dist == float('inf') or dist <= 0.1:
                    continue

                angle = scan_msg.angle_min + (i * scan_msg.angle_increment)
                
                # 카메라 화각 범위 안에 있는 포인트만 필터링
                if abs(angle) < half_fov_rad:
                    px = int((self.img_width / 2.0) - (angle * (self.img_width / math.radians(self.camera_fov))))
                    
                    if 0 <= px < self.img_width:
                        cv2.circle(cv_img, (px, 80), 2, (0, 255, 0), -1)

            # 비전 트래킹 BBox 시각화
            v_data = vision_msg.data
            # 데이터 포맷: [ID, x1, y1, x2, y2, ID, x1, y1, x2, y2, ...]
            for i in range(0, len(v_data), 5):
                obj_id = int(v_data[i])
                x1, y1, x2, y2 = map(int, v_data[i+1:i+5])
                cx = (x1 + x2) // 2
                
                # 객체 박스
                cv2.rectangle(cv_img, (x1, y1), (x2, y2), (255, 0, 0), 2)
                # 매칭 기준점 수직선
                cv2.line(cv_img, (cx, 0), (cx, 480), (0, 255, 255), 1)
                # 객체 ID 텍스트
                cv2.putText(
                    cv_img, 
                    f"ID: {obj_id}", 
                    (x1, y1 - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2
                )

            cv2.imshow("Sensor Fusion Debug View", cv_img)
            cv2.waitKey(1)

        except Exception as e:
            self.get_logger().error(f"⚠️ Callback Error: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = FusionVisualizer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        self.get_logger().info("🛑 Visualizer shutting down...")
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()