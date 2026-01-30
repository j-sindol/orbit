import os

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

# 환경 변수 로드
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "sensor/data")

# 계정 정보 로드
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

client = mqtt.Client()


# 연결 콜백
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(
            f"[MQTT Broker 연결 성공] ({MQTT_BROKER}:{MQTT_PORT})", flush=True
        )
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"[MQTT 연결 실패] Code: {rc}", flush=True)


# 메시지 수신 콜백
def on_message(client, userdata, msg):

    try:
        payload = msg.payload.decode()
        # DB 저장 로직 추가 예정
        print(
            f"[메시지 도착]: [토픽]={msg.topic} -> [페이로드]={payload}",
            flush=True,
        )
    except Exception as e:
        print(f"[메시지 수신 중 에러 발생]: {e}", flush=True)


# 콜백 등록
client.on_connect = on_connect
client.on_message = on_message


# MQTT 시작
def start_mqtt():
    try:
        if MQTT_USERNAME and MQTT_PASSWORD:
            client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
            print(
                f"[MQTT 인증 정보 설정 완료]: (User: {MQTT_USERNAME})",
                flush=True,
            )

        # 연결 시도
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()
    except Exception as e:
        print(f"[MQTT 시작 실패: {e}")


# MQTT 종료
def stop_mqtt():
    client.loop_stop()
    client.disconnect()
