# kids_google_tts_ros 토픽 정리

이 패키지는 Text-To-Speech(TTS) 재생 기능을 제공하고, upstream(STT 등)에서 게이팅에 사용할 수 있도록 speaking 상태 신호를 publish 합니다.

## ROS 토픽

### /dialog/ai_text
- **방향**: `google_tts_node`가 subscribe
- **타입**: `std_msgs/String`
- **발행 노드(일반)**: `kids_ws_ros/jetson_mqtt_response_node`
- **설명**: 합성 및 재생할 어시스턴트 응답 텍스트를 수신합니다.

메시지 예시(plain string):

```text
안녕하세요. 무엇을 도와드릴까요?
```

### /dialog/is_speaking
- **방향**: `google_tts_node`가 publish
- **타입**: `std_msgs/Bool`
- **설명**: 로봇이 말하고 있는 상태(speaking)를 나타냅니다.
- **동작**:
  - 합성/재생 직전에 `True` publish
  - 재생이 끝나면 `False` publish
- **일반적인 구독 노드**: `kids_stt_ros/jetson_stt_node` (`True` 동안 마이크 스트림을 닫음)

## 주요 파라미터

`config/google_tts.yaml`에서 설정합니다.

- **in_topic**: 입력 텍스트 토픽 (기본 `/dialog/ai_text`)
- **is_speaking_topic**: speaking 상태 토픽 (기본 `/dialog/is_speaking`)
- **audio_device**: ALSA PCM 장치 이름 (예: `default`, `hw:3,0`, `plughw:3,0`)
- **credentials_path**: Google credentials JSON 경로
- **enable_cache/cache_dir**: 합성 음성 캐시 설정

추가 파라미터:
- **max_queue**: 입력 텍스트 큐 최대 길이

큐 동작:
- 큐가 가득 찬 상태에서 새 텍스트가 들어오면, 노드는 해당 텍스트를 drop 하고 경고 로그를 남깁니다.
