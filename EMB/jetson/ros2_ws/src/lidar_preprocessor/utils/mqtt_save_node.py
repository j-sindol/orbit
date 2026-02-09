#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from my_robot_interfaces.msg import TargetObject
from rclpy.qos import QoSProfile, ReliabilityPolicy
import json
import time
import os

class MqttSaveNode(Node):
    def __init__(self):
        super().__init__('mqtt_save_node')

        # QoS 설정 (기존 노드와 동일하게 맞춤)
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            depth=10
        )

        # 저장할 파일명 설정
        self.file_name = f"sensor_dump_{int(time.time())}.jsonl"
        self.get_logger().info(f"💾 데이터 저장을 시작합니다: {self.file_name}")

        # /target_object 구독
        self.subscription = self.create_subscription(
            TargetObject,
            '/target_object',
            self.listener_callback,
            qos_profile)

    def listener_callback(self, msg):
        # 저장할 데이터 구조 생성
        payload = {
            "dist": round(msg.distance, 3),
            "angle": round(msg.angle_deg, 3),
            "detected": round(msg.detected, 3),
            "timestamp": time.time()  # 재현 시 간격 유지를 위해 포함
        }

        # 파일을 매번 열고 닫는 방식 (안전함)
        try:
            with open(self.file_name, 'a') as f:
                f.write(json.dumps(payload) + '\n')
            # self.get_logger().info(f"Recorded: Dist {payload['dist']}")
        except Exception as e:
            self.get_logger().error(f"파일 저장 중 오류 발생: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = MqttSaveNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("⏹️ 저장을 중단합니다.")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()