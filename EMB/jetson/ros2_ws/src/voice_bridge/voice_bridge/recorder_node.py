import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import sounddevice as sd
from scipy.io import wavfile
import os
from datetime import datetime
import numpy as np

class VoiceBridgeNode(Node):
    def __init__(self):
        super().__init__('voice_bridge_node')
        
        # 파라미터 선언 (Brio 100 및 USB 환경에 최적화)
        self.declare_parameter('device_id', 0) #
        self.declare_parameter('sample_rate', 48000) #
        self.declare_parameter('duration', 5)
        self.declare_parameter('channels', 1) #
        self.declare_parameter('save_path', os.getcwd()) 
        
        self.save_dir = self.get_parameter('save_path').get_parameter_value().string_value

        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
            self.get_logger().info(f"새로운 저장 폴더 생성됨: {self.save_dir}")

        self.get_logger().info('🎙️ Brio 100 웹캠 마이크 기반 Voice Bridge Node 가동!')
        self.record_and_save()

    def record_and_save(self):
        device_id = self.get_parameter('device_id').value
        sample_rate = self.get_parameter('sample_rate').value
        duration = self.get_parameter('duration').value
        save_path = self.get_parameter('save_path').value
        channels = self.get_parameter('channels').value

        try:
            self.get_logger().info(f'[{duration}초 동안 녹음 시작 (USB Device: {device_id})...]')
            
            # USB 웹캠은 float32가 가장 안정적이며 변환이 필요 없습니다.
            recording = sd.rec(int(duration * sample_rate), 
                               samplerate=sample_rate, 
                               channels=channels, 
                               device=device_id,
                               dtype='float32')
            sd.wait()

            # 자동 음량 조절 (Normalizing): 가장 큰 소리를 기준으로 전체 볼륨을 키웁니다.
            max_val = np.max(np.abs(recording))
            if max_val > 0:
                recording = recording / max_val
            
            # 파일명 생성
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(save_path, f'voice_{timestamp}.wav')
            
            # 저장
            wavfile.write(filename, sample_rate, recording)
            self.get_logger().info(f'✅ 녹음 완료 및 정규화 적용! 저장 위치: {filename}')
            
        except Exception as e:
            self.get_logger().error(f'❌ 웹캠 마이크 캡처 실패: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = VoiceBridgeNode()
    rclpy.spin_once(node)
    node.destroy_node()
    rclpy.shutdown()