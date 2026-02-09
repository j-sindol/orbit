# kids_stt_ros 토픽 정리

이 패키지는 디바이스(Jetson)에서 동작하는 Speech-To-Text(STT) 파이프라인을 제공하고, 인식된 사용자 발화를 ROS 토픽으로 publish 합니다. 이후 downstream 브릿지(예: MQTT bridge)가 이를 받아 백엔드 서비스로 전달할 수 있습니다.

## ROS 토픽

### /dialog/user_text
- **방향**: `jetson_stt_node`가 publish
- **타입**: `std_msgs/String`
- **설명**: STT가 인식한 사용자 발화를 내보내는 토픽입니다.
- **페이로드**: JSON 문자열(문자열 안에 JSON)
- **예시**:

```json
{
  "request_id": "f4620202-c199-4a5f-a253-e6e4fe51a604",
  "device_id": "A304-DEV-0001",
  "text": "날씨 알려줄래?"
}
```

비고:
- downstream `kids_ws_ros` 브릿지는 여기서 `text` 필드를 추출해 사용합니다.
- `jetson_stt_node`에서 아래 파라미터 기반으로 segment 품질 필터링을 적용합니다.

### /dialog/is_listening
- **방향**: `jetson_stt_node`가 publish
- **타입**: `std_msgs/Bool`
- **설명**: STT 노드가 현재 실제로 녹음/리스닝 중인지 나타냅니다.

### /dialog/session_start
- **방향**: `jetson_stt_node`가 publish
- **타입**: `std_msgs/String`
- **설명**: 멀티턴 대화(conversation window)가 활성화될 때 발행됩니다.

### /dialog/session_end
- **방향**: `jetson_stt_node`가 publish
- **타입**: `std_msgs/String`
- **설명**: 멀티턴 대화(conversation window)가 종료될 때 발행됩니다.

### /dialog/is_speaking
- **방향**: `jetson_stt_node`가 subscribe
- **타입**: `std_msgs/Bool`
- **설명**: 로봇이 말하는 중인지 여부입니다. `True`인 동안 STT는 피드백(로봇 음성 재입력)을 막기 위해 마이크 스트림을 닫습니다.
- **일반적인 publish 노드**: `kids_google_tts_ros/google_tts_node`

### /dialog/mqtt_conversation_status
- **방향**: `jetson_stt_node`가 subscribe
- **타입**: `std_msgs/Bool`
- **설명**: `kids_ws_ros/jetson_mqtt_bridge_node`가 MQTT publish ACK를 받았을 때 `True` pulse를 발행합니다.
- **동작**:
  - STT 노드는 이 pulse를 받으면 `conversation_timeout_sec` 타이머를 **연장(갱신)**하여, "실제로 서버로 전송된 발화"를 기준으로 대화 유지 시간을 계산할 수 있게 합니다.

## 주요 파라미터(토픽 동작과 연관)

예: `config/jetson_stt_mic.yaml`에서 설정합니다.

- **out_topic**: 인식 텍스트 출력 토픽 이름 (기본 `/dialog/user_text`)
- **listening_topic**: 리스닝 상태 토픽 이름 (기본 `/dialog/is_listening`)
- **robot_speaking_topic**: speaking 게이트 입력 토픽 이름 (기본 `/dialog/is_speaking`)
- **conversation_timeout_sec**: 멀티턴 대화 유지 시간
- **mqtt_sent_topic**: MQTT publish ACK pulse 입력 토픽 (기본 `/dialog/mqtt_conversation_status`)

### End trigger (강제 종료 키워드)
`end_triggers` 파라미터에 포함된 문자열이 인식 텍스트에 포함되면, 현재 대화(conversation window)를 강제로 종료합니다.

### WAV 프롬프트(옵션)
`enable_wav_prompts=true`인 경우:
- wakeword 감지 시 `wakeword_prompt_wav` 재생
- end trigger로 강제 종료 시 `end_prompt_wav` 재생

복수 wakeword(옵션):
- openWakeWord 모델을 여러 개 로드하면 `predict()`가 key별 score를 제공합니다.
- STT 노드는 score가 가장 높은 key를 선택하고, `wakeword_threshold`를 넘으면 wakeword로 판정합니다.

### Faster-Whisper segment 품질 임계값
아래 기준으로 `segment.text`를 최종 transcript에 포함할지 결정합니다.

- **min_avg_logprob**: `avg_logprob < min_avg_logprob` 인 segment는 제외 (기본 `-1.0`)
- **max_no_speech_prob**: `no_speech_prob > max_no_speech_prob` 인 segment는 제외 (기본 `0.6`)
- **max_compression_ratio**: `compression_ratio > max_compression_ratio` 인 segment는 제외 (기본 `2.4`)
