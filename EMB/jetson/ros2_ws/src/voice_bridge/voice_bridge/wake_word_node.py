import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
import sounddevice as sd
from vosk import Model, KaldiRecognizer
import numpy as np
import queue
import json
import os
import sys

class WakeWordNode(Node):
    def __init__(self):
        super().__init__('wake_word_node')
        self.declare_parameter('device_id', 0)
        self.declare_parameter('sample_rate', 48000)
        self.declare_parameter('model_path', os.path.expanduser('~/model'))
        self.declare_parameter('volume_threshold', 0.02)
        
        self.threshold = self.get_parameter('volume_threshold').value
        
        model_path = self.get_parameter('model_path').value
        if not os.path.exists(model_path):
            self.get_logger().error(f"❌ 모델 경로를 찾을 수 없습니다: {model_path}")
            sys.exit(1)

        self.model = Model(model_path)
        self.recognizer = KaldiRecognizer(self.model, self.get_parameter('sample_rate').value)
        self.q = queue.Queue()
        
        self.trigger_pub = self.create_publisher(Bool, '/voice_trigger', 10)
        self.get_logger().info('🎙️ 호출어 감시 노드 가동 중... "아아"라고 불러보세요.')

    def callback(self, indata, frames, time, status):
        if status:
            self.get_logger().warn(str(status))
        self.q.put(bytes(indata))

    def listen(self):
        device_id = self.get_parameter('device_id').value
        sample_rate = self.get_parameter('sample_rate').value

        # 마이크를 닫았다 열었다 할 수 있게 큰 루프를 하나 더 만듭니다.
        while rclpy.ok():
            self.get_logger().info('👂 호출어 대기 중...')
            try:
                # with 문이 종료되면 마이크 장치가 자동으로 해제됩니다.
                with sd.RawInputStream(samplerate=sample_rate, blocksize=8000,
                                       device=device_id, dtype='int16', 
                                       channels=1, callback=self.callback):
                    
                    while rclpy.ok():
                        try:
                            data = self.q.get(timeout=0.1) 
                            audio_data = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                            volume_norm = np.sqrt(np.mean(audio_data**2))

                            self.get_logger().info(f"🔊 음량: {volume_norm:.4f} (임계값: {self.threshold})")
                            
                            if volume_norm > self.threshold:
                                if self.recognizer.AcceptWaveform(data):
                                    result = json.loads(self.recognizer.Result())

                                    text = result.get("text", "").replace(" ", "")
                                    self.get_logger().info(f"✅ 최종 인식: '{text}'")
                                    
                                    if "아아" in result.get("text", ""):
                                        self.get_logger().info("🎯 호출어 감지! 녹음 노드에 마이크를 양보합니다.")
                                        self.trigger_pub.publish(Bool(data=True))
                                        # [핵심] break를 걸어 with 문을 빠져나감 -> 마이크 해제!
                                        break 
                        except queue.Empty:
                            continue
                
                # 녹음 노드가 5초 동안 마이크를 쓸 수 있게 충분히 기다려줍니다.
                import time
                time.sleep(6.5) 
                self.get_logger().info("🔄 녹음 완료 예상. 다시 귀를 엽니다.")

            except Exception as e:
                self.get_logger().error(f"❌ 마이크 에러: {e}")
                import time
                time.sleep(1.0)

def main(args=None):
    rclpy.init(args=args)
    node = WakeWordNode()
    try:
        node.listen() 
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()