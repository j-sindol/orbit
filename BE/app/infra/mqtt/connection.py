import asyncio
import json
import logging
import os

import aiomqtt
from app.core.db.session import SessionLocal
from app.domains.telemetry.schema import MQTTMessageSchema
from app.domains.telemetry.service import save_sensor_data
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# 환경 변수 로드
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "sensor/data")

# 계정 정보 로드
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")


# 메시지 수신 함수
async def run_mqtt_listener():
    while True:
        try:
            logger.info(f"[MQTT Broker 연결 시도]: {MQTT_BROKER}:{MQTT_PORT}")

            # 비동기 Context Manager 사용
            async with aiomqtt.Client(
                hostname=MQTT_BROKER,
                port=MQTT_PORT,
                username=MQTT_USERNAME,
                password=MQTT_PASSWORD,
            ) as client:

                logger.info("[MQTT Broker 연결 성공 - 구독 시작]")
                await client.subscribe(MQTT_TOPIC)

                # 메시지가 오면 바로 실행 (Non-blocking)
                async for message in client.messages:
                    try:
                        payload = message.payload.decode()
                        json_data = json.loads(payload)

                        validated_data = MQTTMessageSchema(**json_data)

                        # DB 저장
                        async with SessionLocal() as db:
                            await save_sensor_data(db, validated_data)

                    except json.JSONDecodeError:
                        logger.error(
                            f"[MQTT JSON 형식 오류]: {message.payload}"
                        )
                    except Exception as e:
                        logger.error(f"[MQTT 메시지 처리 오류]: {e}")

        except aiomqtt.MqttError as e:
            logger.error(f"[MQTT 연결 끊김] (5초 후 재시도): {e}")
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"[MQTT 에러 발생]: {e}")
            await asyncio.sleep(5)
