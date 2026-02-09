import json
import time
import paho.mqtt.client as mqtt

# --- 설정 ---
FILE_NAME = "sensor_dump_XXXXX.jsonl" # 받은 파일명으로 수정
MQTT_BROKER = "localhost" 
TOPIC = "rpi/lidar/target"
# -----------

client = mqtt.Client()

def start_playback():
    client.connect(MQTT_BROKER, 1883)
    print(f"🚀 {FILE_NAME} 파일 재생 시작...")

    last_ts = None
    with open(FILE_NAME, 'r') as f:
        for line in f:
            data = json.loads(line)
            ts = data.pop('timestamp') # 시간 정보 추출

            # 실제 시간 간격만큼 대기 (너무 빠르면 테스트가 힘드니까요)
            if last_ts is not None:
                delay = ts - last_ts
                if delay > 0:
                    time.sleep(delay)

            client.publish(TOPIC, json.dumps(data))
            print(f"Sent: {data}")
            last_ts = ts

    print("🏁 데이터 재생 완료!")
    client.disconnect()

if __name__ == "__main__":
    start_playback()