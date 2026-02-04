import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import os
import io
import boto3
import json
import threading
import paho.mqtt.client as mqtt
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

def load_env_from_ws_root():
    current_path = Path(__file__).resolve()
    for parent in current_path.parents:
        env_file = parent / '.env'
        if env_file.exists():
            return env_file
    return None

class CaptureNode(Node):
    def __init__(self):
        super().__init__('capture_node')
        self.bridge = CvBridge()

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

        self.device_id = "A304-DEV-0001"

        # S3
        self.s3_client = boto3.client('s3')
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
        self.region = os.getenv('S3_REGION', 'ap-northeast-2')
        
        # 2. 클라이언트 초기화
        self.s3_client = boto3.client('s3', 
            region_name=self.region
        )
        self.mqtt_client = mqtt.Client()

        # mqtt
        self.mqtt_host = os.getenv('MQTT_HOST')
        self.mqtt_port = int(os.getenv('MQTT_PORT', 1883))
        self.mqtt_user = os.getenv('MQTT_USER')
        self.mqtt_password = os.getenv('MQTT_PASSWORD')
        self.mqtt_topic = f"orbit/{self.device_id}/event/img"


        self.mqtt_client.username_pw_set(self.mqtt_user, self.mqtt_password)
        self.get_logger().info(f"🔑 MQTT 인증 정보 설정 완료: {self.mqtt_user}")

        try:
            self.mqtt_client.connect(self.mqtt_host, self.mqtt_port, 60)
            self.mqtt_client.loop_start()
            self.get_logger().info(f"✅ MQTT 브로커 연결 성공: {self.mqtt_host}")
            
        except Exception as e:
            self.get_logger().error(f"❌ MQTT 연결 실패: {e}")
        
        self.declare_parameter('capture_interval', 30.0)
        self.timer_period = self.get_parameter('capture_interval').get_parameter_value().double_value

        self.timer = self.create_timer(
            self.timer_period, # (sec)
            self.scheduled_timer_callback
        )

        self.image_sub = self.create_subscription(
            Image, 
            '/camera/image_raw', 
            self.image_callback, 
            qos_profile)

        self.trigger_sub = self.create_subscription(
            String, 
            '/capture_trigger', 
            self.process_capture, 
            qos_profile)

        self.latest_frame = None

    def image_callback(self, msg):
        self.latest_frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")

    def scheduled_timer_callback(self):
        self.get_logger().info("⏰ Scheduled Timer Trigger")
        self.process_capture()
    
    def process_capture(self, msg=None):
        if msg:
            self.get_logger().info(f"📩 토픽 트리거 수신: {msg.data}")
            
        if self.latest_frame is not None:
            frame_to_send = self.latest_frame.copy()            
            timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            filestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"child_{filestamp}.jpg"
            
            threading.Thread(
                target=self.upload_to_s3,
                args=(frame_to_send, file_name, timestamp),
            ).start()
    
    def upload_to_s3(self, frame, file_name, timestamp):
        self.get_logger().info(f"🔍 [DEBUG] 업로드 시작: bucket='{self.bucket_name}', key='{file_name}'")
        self.get_logger().info(f"🔍 [DEBUG] MQTT 정보: topic='{self.mqtt_topic}', host='{self.mqtt_host}'")
        
        try:
            if self.bucket_name is None:
                self.get_logger().error("❌ [FATAL] AWS_BUCKET_NAME이 None입니다! .env 로드 확인 필요.")
                return

            success, buffer = cv2.imencode('.jpg', frame)
            if not success:
                self.get_logger().error("Image encoding failed")
                return
            
            io_buf = io.BytesIO(buffer)

            self.get_logger().info(f"📤 S3 전송 시도 중... (Bucket: {self.bucket_name})")
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_name,
                Body=io_buf,
                ContentType='image/jpeg'
            )
            self.get_logger().info(f"✅ S3 업로드 성공: {file_name}")

            payload = {
                'device_id' : self.device_id,
                'bucket': self.bucket_name, 
                'image_key': file_name,
                'timestamp': timestamp
            }

            self.get_logger().info(f"📡 MQTT 발행 시도: {self.mqtt_topic}")
            self.mqtt_client.publish(self.mqtt_topic, json.dumps(payload), qos=1)
        
        except Exception as e:
            self.get_logger().error(f"❌ S3 업로드 또는 MQTT 전송 실패: {e}")

def main():
    rclpy.init()
    node = CaptureNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()