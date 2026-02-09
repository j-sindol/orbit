#!/usr/bin/env python3

import os
import json
import rclpy
from pathlib import Path
from dotenv import load_dotenv
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from my_robot_interfaces.msg import TargetObject
import paho.mqtt.client as mqtt

def load_env_from_ws_root():
    current_path = Path(__file__).resolve()
    for parent in current_path.parents:
        env_file = parent / '.env'
        if env_file.exists():
            return env_file
    return None

class MqttBridgeNode(Node):
    def __init__(self):
        super().__init__('mqtt_bridge_node')

        # 1. QoS 및 환경 변수 로드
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

        # 2. MQTT 설정
        self.mqtt_host = os.getenv('MQTT_HOST', 'localhost')
        self.mqtt_port = int(os.getenv('MQTT_PORT', 1883))
        self.mqtt_user = os.getenv('MQTT_USER')
        self.mqtt_pass = os.getenv('MQTT_PASSWORD')
        self.mqtt_topic = "rpi/fusion/target"

        self.mqtt_client = mqtt.Client()
        if self.mqtt_user and self.mqtt_pass:
            self.mqtt_client.username_pw_set(self.mqtt_user, self.mqtt_pass)

        # 콜백 등록
        self.mqtt_client.on_connect = self.on_connect
        
        try:
            self.mqtt_client.connect(self.mqtt_host, self.mqtt_port)
            self.mqtt_client.loop_start()
        except Exception as e:
            self.get_logger().error(f"❌ MQTT 접속 실패: {e}")

        # 3. /final_target 구독 (fusion_node로부터 수신)
        self.subscription = self.create_subscription(
            TargetObject,
            '/final_target',
            self.listener_callback,
            qos_profile)

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.get_logger().info("✅ MQTT 브로커 연결 성공!")
        else:
            self.get_logger().error(f"❌ 연결 실패 (RC: {rc})")

    def listener_callback(self, msg):
        payload = {
            "dist": round(msg.distance, 3),
            "angle": round(msg.angle_deg, 3),
            "detected": msg.detected
        }
        
        # MQTT 발행
        self.mqtt_client.publish(self.mqtt_topic, json.dumps(payload))
        # self.get_logger().info(f"📤 전송: {payload['distance']}m")

    def destroy_node(self):
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = MqttBridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()