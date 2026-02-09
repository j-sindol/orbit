import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
from rclpy.qos import QoSProfile, ReliabilityPolicy
from dotenv import load_dotenv
from pathlib import Path
import boto3
from datetime import datetime
import os

def load_env_from_ws_root():
    current_path = Path(__file__).resolve()
    for parent in current_path.parents:
        env_file = parent / '.env'
        if env_file.exists():
            return env_file
    return None

class S3CameraTestNode(Node):
    def __init__(self):
        super().__init__('s3_test_node')

        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            depth=10
        )

        env_path = load_env_from_ws_root()
        if env_path:
            load_dotenv(dotenv_path=env_path)
            self.get_logger().info(f"✅ .env 로드 완료: {env_path}")
        else:
            self.get_logger().error("❌ .env 파일을 찾을 수 없습니다!")
        
        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw', 
            self.listener_callback,
            qos_profile)

        self.bridge = CvBridge()
        self.s3 = boto3.client('s3')
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
        self.has_uploaded = False 

    def listener_callback(self, data):
        if self.has_uploaded:
            return # 테스트용이므로 한 번만 업로드하고 멈춤

        # ROS2 메시지를 OpenCV 이미지로 변환
        current_frame = self.bridge.imgmsg_to_cv2(data, 'bgr8')
        
        # 파일명 생성
        file_name = f"ros2_test_{datetime.now().strftime('%H%M%S')}.jpg"
        local_path = f"../tmp/{file_name}" # 임시 폴더에 저장

        # 로컬 저장
        cv2.imwrite(local_path, current_frame)
        
        # S3 업로드
        try:
            self.get_logger().info(f'S3 업로드 시도 중: {file_name}')
            self.s3.upload_file(local_path, self.bucket_name, file_name)
            self.get_logger().info('업로드 성공!')
            self.has_uploaded = True
        except Exception as e:
            self.get_logger().error(f'업로드 실패: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = S3CameraTestNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()