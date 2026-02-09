from faster_whisper import WhisperModel
import base64
# 1. 8GB 환경 최적화 설정
# small 모델을 써도 2~3GB 정도만 차지하므로 ROS2와 공존 가능합니다.
model_size = "/home/a304/ros2_ws/src/kids_stt_ros/models/whisper-base-komixv2-bin" 
device = "cuda" 
compute_type = "int8" # 8GB라도 int8이 속도 면에서 유리합니다 (float16보다 약 2배 빠름)

print(f"🚀 모델 로딩 중... ({model_size} / {device} / {compute_type})")

try:
    model = WhisperModel(
        model_size,
        device=device,
        compute_type=compute_type
    )
    print("✅ 모델 로드 완료!")
except Exception as e:
    print(f"❌ 모델 로드 실패: {e}")
    # 혹시라도 에러나면 CPU로 Fallback
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

def transcribe_realtime(audio_data):
    segments, info = model.transcribe(
        audio_data,
        beam_size=1,            # 1: 속도 최우선 (실시간용) / 5: 정확도 우선
        language="ko",          # 한국어 고정 (언어 감지 시간 절약)
        condition_on_previous_text=False, # 이전 문맥 참조 끄기 (실시간성 강화)
        vad_filter=True,        # 무음 구간 스킵
        vad_parameters=dict(min_silence_duration_ms=500)
    )
    
    # 제너레이터이므로 리스트로 변환해야 텍스트가 추출됨
    result_text = " ".join([s.text for s in segments])

    return result_text

print(transcribe_realtime("sample.wav"))