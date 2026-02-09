# kids_ws_ros 토픽 정리

이 패키지는 ROS 토픽을 MQTT로 브릿지(STT → 백엔드)하고, 백엔드의 MQTT 응답을 다시 ROS로 브릿지(백엔드 → TTS)합니다.

## ROS 토픽

### /dialog/user_text
- **방향**: `jetson_mqtt_bridge_node`가 subscribe
- **타입**: `std_msgs/String`
- **발행 노드(일반)**: `kids_stt_ros/jetson_stt_node`
- **설명**: STT가 인식한 사용자 발화를 수신합니다.

`jetson_mqtt_bridge_node`는 payload가 JSON 문자열인 경우 `text`(또는 `user_text`) 필드를 추출해 사용합니다.

### /dialog/mqtt_conversation_status
- **방향**: `jetson_mqtt_bridge_node`가 publish
- **타입**: `std_msgs/Bool`
- **설명**: "MQTT publish ACK를 받았다"를 알리는 단순 신호(pulse) 토픽입니다.
- **동작**:
  - `paho-mqtt`의 `on_publish` 콜백을 통해 broker ACK가 들어오면 `True`를 publish 합니다.
- **파라미터**:
  - `ack_topic` (기본 `/dialog/mqtt_conversation_status`)

주의:
- 이 pulse는 **대화(conversation) publish**에 대해서만 발생합니다.
- presence/status publish에는 ACK pulse를 트래킹하지 않습니다.

### /dialog/ai_text
- **방향**: `jetson_mqtt_response_node`가 publish
- **타입**: `std_msgs/String`
- **구독 노드(일반)**: `kids_google_tts_ros/google_tts_node`
- **설명**: 백엔드/LLM의 응답 텍스트를 ROS로 전달하여 TTS가 발화할 수 있게 합니다.

### /dialog/conversation_status
- **방향**: `jetson_mqtt_bridge_node`가 publish (옵션)
- **타입**: `std_msgs/String`
- **설명**: 내부 상태(presence/status)를 ROS로 배포합니다.
- **payload 예시**:

```json
{"status":"kids"}
```

status 값:
- `kids`: 의미 있는 사용자 발화를 MQTT로 publish 했을 때
- `robots`: `/dialog/is_speaking`이 `True`로 상승 에지일 때

## MQTT 토픽

### orbit/{device_id}/event/conversation
- **방향**: `jetson_mqtt_bridge_node`가 publish
- **QoS**: 파라미터 `mqtt_qos` (기본 `1`)
- **설명**: 사용자 발화를 백엔드로 전송합니다.
- **디바이스 바인딩**: `mqtt_topic_template`에 `{device_id}`를 채워 토픽을 만듭니다.

현재 publish 스키마(`jetson_mqtt_bridge_node._emit_event()` 구현 기준):

```json
{
  "device_id": "A304-DEV-0001",
  "timestamp": "2026-02-05T08:54:03.359611Z",
  "data": {
    "text": "날씨 알려줄래?"
  }
}
```

의미 판단 게이팅(Option A):
- 브릿지는 `_is_meaningful(text)`가 `True`인 경우에만 MQTT로 publish 합니다.
- 판단 기준:
  - `min_text_len`
  - 문장에 `?` / `？`가 포함되면 통과
  - `valid_endings`로 끝나면 통과
  - `question_keywords` / `intent_keywords` / `meaningful_keywords` 중 하나라도 부분 문자열로 포함되면 통과
  - 옵션: `reject_declarative_da_without_intent=true` 인 경우, `...다`로 끝나는 평서문은 (질문/의도 키워드가 없으면) 제외

추가 동작(중복/연속 발화 제어):
- `first_message_only=true`인 경우, 의미 있는 문장이 들어와도 **첫 번째만 publish**하고 나머지는 suppression window 동안 drop 합니다.
- window는 `first_message_only_window_sec`이며, `0`이면 `session_timeout_sec`를 사용합니다.

TTS 연동 게이팅(로봇이 말할 때 STT 전달 차단):
- `gate_while_tts_speaking=true`인 경우,
  - `/dialog/is_speaking=True` 동안 들어오는 `/dialog/user_text`는 MQTT로 전달하지 않고 drop 합니다.
  - `tts_grace_period_sec` 동안은 speaking 종료 직후에도 drop 합니다.

In-flight(응답 대기) 게이팅:
- `gate_while_waiting_tts=true`인 경우,
  - 의미 있는 문장을 MQTT로 publish한 직후부터 `waiting_tts_timeout_sec` 동안은 추가 `/dialog/user_text`를 drop 합니다.
  - 그 사이에 `/dialog/is_speaking`이 실제로 시작되면(in-flight → TTS 시작), TTS가 끝나는 순간 in-flight를 해제합니다.
  - TTS가 시작되지 않으면 timeout 후 자동 해제합니다.

### orbit/{device_id}/event/response
- **방향**: `jetson_mqtt_response_node`가 subscribe
- **QoS**: 파라미터 `mqtt_qos` (기본 `1`)
- **설명**: 백엔드의 응답을 수신하고 `/dialog/ai_text`로 publish 합니다.

토픽 이름은 `mqtt_response_topic_template`로 변경 가능합니다.

지원하는 payload 스키마(노드가 아래 후보 중 가장 먼저 발견한 non-empty 텍스트를 사용):
- `text`
- `ai_text`
- `result.ai_text` (common backend shape)
- `payload.data.text`, etc.

백엔드 payload 예시(지원됨):

```json
{
  "job_id": 52,
  "status": "DONE",
  "result": {
    "user_text": "올해 되었을 때",
    "ai_text": "..."
  }
}
```

## Launch 파일

- `launch/mqtt_bridge_launch.py`
  - `jetson_mqtt_bridge_node` 실행
  - `config/jetson_mqtt_bridge.yaml` 로드

- `launch/mqtt_response_launch.py`
  - `jetson_mqtt_response_node` 실행
  - `config/jetson_mqtt_response.yaml` 로드
