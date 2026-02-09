import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2

class VisualizerNode(Node):
    def __init__(self):
        super().__init__('visualizer_node')
        self.bridge = CvBridge()

        self.latest_results = []

        # QoS 프로필 정의
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT, # 최신 이미지 우선 수신
            depth=10
        )

        # 트래킹 좌표 수신
        self.sub_data = self.create_subscription(
            Float32MultiArray,
            '/tracking/results',
            self.data_callback,
            qos_profile
        )

        # 원본 이미지 수신
        self.sub_image = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            qos_profile
        )

    def data_callback(self, msg):
        self.latest_results = msg.data

    def image_callback(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            h, w, _ = frame.shape

            # 2. 박스 그리기 로직
            results = self.latest_results # 콜백 중 데이터 변함 방지
            
            # 데이터 개수에 맞춰 step 조절 (예: id 포함 5개면 5, 좌표만 4개면 4)
            step = 6 
            
            if len(results) >= step:
                for i in range(0, len(results), step):
                    # 배열 범위를 벗어나는지 미리 체크 (안전장치)
                    if i + step > len(results):
                        break
                        
                    # 데이터 구조에 따라 인덱스 수정
                    # id가 포함된 5개 구조라면: obj_id = int(results[i]), bbox = results[i+1:i+5]
                    # 좌표만 4개라면:
                    obj_id = int(results[i])
                    bbox = results[i+1:i+5] # x1, y1, x2, y2
                    sim = results[i+5]
                    
                    x1, y1 = int(bbox[0]), int(bbox[1])
                    x2, y2 = int(bbox[2]), int(bbox[3])

                    # 픽셀 값이 아니라 0~1 사이 정규화 값일 경우 대비 (안전 코드)
                    if bbox[0] < 1.0 and bbox[2] < 1.0:
                        x1, x2 = int(x1 * w), int(x2 * w)
                        y1, y2 = int(y1 * h), int(y2 * h)

                    # cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                    color = (0, 255, 0) if sim > 0.4 else (0, 255, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

                    # 텍스트 정보 표시
                    info_text = f"Obj: {x2-x1}x{y2-y1}"
                    cv2.putText(frame, info_text, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            # 3. 출력 최적화
            display_frame = cv2.resize(frame, (320, 240)) 
            cv2.imshow("Jetson Tracking Debug", display_frame)
            cv2.waitKey(1)
            
        except Exception as e:
            # 에러가 나더라도 노드가 죽지 않게 로깅만
            self.get_logger().error(f"❌ 시각화 에러: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = VisualizerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()