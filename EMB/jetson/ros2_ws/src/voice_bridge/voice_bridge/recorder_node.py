import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String
import sounddevice as sd
from scipy.io import wavfile
import os
from datetime import datetime
import numpy as np

class RecorderNode(Node):
    def __init__(self):
        super().__init__('recorder_node')
        
        # 1. 파라미터 선언 (Brio 100 최적화)
        self.declare_parameter('device_id', 0)
        self.declare_parameter('sample_rate', 48000)
        self.declare_parameter('duration', 5)
        self.declare_parameter('channels', 1)
        self.declare_parameter('save_path', os.getcwd()) 
        
        # 저장 경로 폴더 생성 확인
        save_path = self.get_parameter('save_path').value
        if not os.path.exists(save_path):
            os.makedirs(save_path)
            self.get_logger().info(f"📁 새로운 저장 폴더 생성됨: {save_path}")

        # 2. 구독 및 발행 설정
        # 호출어 노드나 인터랙션 노드로부터 트리거를 받습니다.
        self.create_subscription(
            Bool, 
            '/voice_trigger', 
            self.trigger_callback, 
            10
        )

        # 저장된 파일 경로를 인터랙션(Gemini) 노드로 보냅니다.
        self.file_pub = self.create_publisher(
            String, 
            '/voice_file_path', 
            10
        )

        self.get_logger().info('⏺️ Recorder Node 가동: 트리거 대기 중...')

    def trigger_callback(self, msg):
        """트리거 메시지 수신 시 녹음 실행"""
        if msg.data:
            self.record_and_save()

    def record_and_save(self):
        # 실행 시점에 파라미터 최신값 가져오기
        device_id = self.get_parameter('device_id').value
        sample_rate = self.get_parameter('sample_rate').value
        duration = self.get_parameter('duration').value
        save_path = self.get_parameter('save_path').value
        channels = self.get_parameter('channels').value

        try:
            self.get_logger().info(f'🎤 [{duration}초 녹음 시작 (Device: {device_id})...]')
            
            # 녹음 데이터 생성
            recording = sd.rec(int(duration * sample_rate), 
                               samplerate=sample_rate, 
                               channels=channels, 
                               device=device_id,
                               dtype='int16')
            sd.wait()

            # 자동 음량 조절 (Normalizing)
            max_val = np.max(np.abs(recording))
            if max_val > 0:
                recording = recording / max_val
            
            # 파일명 생성 및 저장
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(save_path, f'voice_{timestamp}.wav')
            
            wavfile.write(filename, sample_rate, recording)
            self.get_logger().info(f'✅ 녹음 완료: {filename}')
            
            # 다음 노드(Gemini)를 위해 파일 경로 발행
            self.file_pub.publish(String(data=filename))
            
        except Exception as e:
            self.get_logger().error(f'❌ 녹음 실패: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = RecorderNode()
    try:
        rclpy.spin(node) # 트리거를 계속 기다려야 하므로 spin을 사용합니다.
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()