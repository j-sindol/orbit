import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import boto3
import paho.mqtt.client as mqtt
import json
import threading
import os

class S3MqttNode(Node):
    def __init__(self):
        super().__init__('s3_mqtt_node')
        
        # 설정 (실제 값으로 수정 필요)
        self.bucket_name = 'your-bucket-name'
        self.mqtt_broker = 'your-server-ip'
        
        # AWS 및 MQTT 초기화
        self.s3_client = boto3.client('s3')
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.connect(self.mqtt_broker, 1883)
        
        self.subscription = self.create_subscription(String, '/upload_request', self.upload_callback, 10)

    def upload_callback(self, msg):
        file_path = msg.data
        # 메인 스레드 방해 금지 (스레드 실행)
        thread = threading.Thread(target=self.process_upload, args=(file_path,))
        thread.start()

    def process_upload(self, file_path):
        file_name = os.path.basename(file_path)
        try:
            # 1. S3 업로드
            self.s3_client.upload_file(file_path, self.bucket_name, file_name)
            url = f"https://{self.bucket_name}.s3.amazonaws.com/{file_name}"
            
            # 2. MQTT 전송
            payload = {"image_url": url, "robot_id": "orin_nano_01"}
            self.mqtt_client.publish("robot/images", json.dumps(payload))
            
            self.get_logger().info(f"✅ Upload success: {url}")
            
            # (선택) 업로드 후 로컬 파일 삭제
            # os.remove(file_path)
            
        except Exception as e:
            self.get_logger().error(f"❌ Upload failed: {str(e)}")

def main():
    rclpy.init()
    node = S3MqttNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
