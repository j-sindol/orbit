import hashlib
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, Full, Queue
from typing import Optional

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String

import alsaaudio  
from google.cloud import texttospeech


@dataclass
class GoogleTtsConfig:
    in_topic: str
    is_speaking_topic: str

    language_code: str
    voice_name: str
    speaking_rate: float
    pitch: float
    sample_rate_hz: int
    enable_ssml: bool

    max_queue: int

    enable_cache: bool
    cache_dir: str
    
    # [추가] 오디오 장치 이름 (예: "plughw:3,0")
    audio_device: str 


class GoogleTtsNode(Node):
    def __init__(self) -> None:
        super().__init__("google_tts_node")

        self.declare_parameter("in_topic", "/dialog/ai_text")
        self.declare_parameter("is_speaking_topic", "/dialog/is_speaking")

        self.declare_parameter("language_code", "ko-KR")
        self.declare_parameter("voice_name", "ko-KR-Chirp3-HD-Pulcherrima")
        self.declare_parameter("speaking_rate", 1.1)
        self.declare_parameter("pitch", 0.0)
        self.declare_parameter("sample_rate_hz", 44100)
        self.declare_parameter("enable_ssml", False)

        self.declare_parameter("max_queue", 10)

        self.declare_parameter("enable_cache", True)
        self.declare_parameter("cache_dir", "/tmp/kids_google_tts_cache")

        self.declare_parameter("credentials_path", "")
        
        # [추가] 카드 3, 디바이스 0을 기본값으로 설정 ("plughw:3,0")
        # hw:3,0은 샘플링 레이트가 안 맞으면 에러나므로 plughw 사용 권장
        self.declare_parameter("audio_device", "plughw:3,0") 

        self._cfg = GoogleTtsConfig(
            in_topic=str(self.get_parameter("in_topic").value),
            is_speaking_topic=str(self.get_parameter("is_speaking_topic").value),
            language_code=str(self.get_parameter("language_code").value),
            voice_name=str(self.get_parameter("voice_name").value),
            speaking_rate=float(self.get_parameter("speaking_rate").value),
            pitch=float(self.get_parameter("pitch").value),
            sample_rate_hz=int(self.get_parameter("sample_rate_hz").value),
            enable_ssml=bool(self.get_parameter("enable_ssml").value),
            max_queue=int(self.get_parameter("max_queue").value),
            enable_cache=bool(self.get_parameter("enable_cache").value),
            cache_dir=str(self.get_parameter("cache_dir").value),
            audio_device=str(self.get_parameter("audio_device").value), # [추가]
        )

        self._speaking_pub = self.create_publisher(
            Bool, self._cfg.is_speaking_topic, 10
        )
        self.create_subscription(String, self._cfg.in_topic, self._on_text, 10)

        self._client: Optional[texttospeech.TextToSpeechClient] = None
        self._client_error: Optional[str] = None
        self._maybe_init_client()

        self._queue: "Queue[str]" = Queue(maxsize=max(1, self._cfg.max_queue))
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        self.get_logger().info(
            f"GoogleTtsNode started: device={self._cfg.audio_device}, voice={self._cfg.voice_name}"
        )

    def destroy_node(self) -> bool:
        self._stop_event.set()
        try:
            self._worker.join(timeout=2.0)
        except Exception:
            pass
        return super().destroy_node()

    def _maybe_init_client(self) -> None:
        if self._client is not None or self._client_error is not None:
            return

        cred = str(self.get_parameter("credentials_path").value or "").strip()
        if not cred:
            # 로컬 개발 환경(gcloud auth application-default login) 사용 시 패스
            # raise RuntimeError("credentials_path parameter is required")
            pass
        elif not os.path.exists(cred):
            raise FileNotFoundError(f"Credentials file does not exist: {cred}")
        
        if cred:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred
            
        try:
            self._client = texttospeech.TextToSpeechClient()
            self._client_error = None
            self.get_logger().info("Google Cloud TTS client initialized")
        except Exception as e:
            self._client_error = str(e)
            self.get_logger().error(f"Failed to init TTS client: {e}")

    def _on_text(self, msg: String) -> None:
        text = (msg.data or "").strip()
        if not text:
            return
        preview = text.replace("\n", " ")
        if len(preview) > 120:
            preview = preview[:120] + "..."
        self.get_logger().info(
            f"tts_text_received topic={self._cfg.in_topic} text_len={len(text)} preview={preview}"
        )
        try:
            self._queue.put_nowait(text)
        except Full:
            self.get_logger().warning(
                f"tts_queue_full drop text_len={len(text)} max_queue={self._cfg.max_queue}"
            )
            return

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                text = self._queue.get(timeout=0.2)
            except Empty:
                continue

            self._set_speaking(True)
            audio = self._synthesize_linear16(text)
            if audio:
                self._play_linear16_alsa(audio) # [변경] 재생 함수 변경
            self._set_speaking(False)

    def _set_speaking(self, is_speaking: bool) -> None:
        self._speaking_pub.publish(Bool(data=bool(is_speaking)))
        self.get_logger().info(
            f"tts_speaking={bool(is_speaking)} topic={self._cfg.is_speaking_topic}"
        )

    def _cache_key(self, text: str) -> str:
        payload = (
            f"{text}|{self._cfg.language_code}|{self._cfg.voice_name}|{self._cfg.speaking_rate}|{self._cfg.pitch}|{self._cfg.sample_rate_hz}|{self._cfg.enable_ssml}"
        )
        return hashlib.sha1(payload.encode("utf-8")).hexdigest()

    def _cache_path(self, key: str) -> Path:
        return Path(self._cfg.cache_dir) / f"{key}.l16"

    def _synthesize_linear16(self, text: str) -> bytes:
        self._maybe_init_client()
        if self._client is None:
            if self._client_error:
                self.get_logger().error(self._client_error)
            return b""

        key = self._cache_key(text)
        if self._cfg.enable_cache:
            cache_path = self._cache_path(key)
            if cache_path.exists():
                return cache_path.read_bytes()

        if self._cfg.enable_ssml:
            synthesis_input = texttospeech.SynthesisInput(ssml=text)
        else:
            synthesis_input = texttospeech.SynthesisInput(text=text)

        voice_params = texttospeech.VoiceSelectionParams(
            language_code=self._cfg.language_code,
            name=self._cfg.voice_name,
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.LINEAR16,
            speaking_rate=self._cfg.speaking_rate,
            pitch=self._cfg.pitch,
            sample_rate_hertz=self._cfg.sample_rate_hz,
        )

        try:
            response = self._client.synthesize_speech(
                input=synthesis_input,
                voice=voice_params,
                audio_config=audio_config,
            )
        except Exception as e:
            self.get_logger().error(f"TTS API Error: {e}")
            return b""

        audio = bytes(response.audio_content or b"")

        if self._cfg.enable_cache and audio:
            os.makedirs(self._cfg.cache_dir, exist_ok=True)
            self._cache_path(key).write_bytes(audio)

        return audio

    # [신규] ALSA를 이용한 재생 함수
    def _play_linear16_alsa(self, audio: bytes) -> None:
        if not audio:
            return
            
        try:
            # ALSA PCM 장치 열기
            # device 예시: "default", "hw:3,0", "plughw:3,0"
            # plughw를 써야 샘플링 레이트 변환(Resampling)을 자동으로 해줍니다.
            device = alsaaudio.PCM(
                type=alsaaudio.PCM_PLAYBACK, 
                mode=alsaaudio.PCM_NORMAL, 
                device=self._cfg.audio_device
            )
            
            # 오디오 설정 (Google TTS 설정과 맞춰야 함)
            device.setchannels(1) # Mono
            device.setrate(self._cfg.sample_rate_hz) # 24000Hz
            device.setformat(alsaaudio.PCM_FORMAT_S16_LE) # Linear16
            
            # 버퍼 크기 설정 (끊김 방지)
            device.setperiodsize(1024)
            
            # 재생 (블로킹 모드이므로 다 쓸 때까지 대기함)
            device.write(audio)
            
        except alsaaudio.ALSAAudioError as e:
            self.get_logger().error(f"ALSA Playback Error (device={self._cfg.audio_device}): {e}")

def main(args=None):
    rclpy.init(args=args)
    node = GoogleTtsNode()
    print("GoogleTtsNode started")
    rclpy.spin(node)
    print("GoogleTtsNode stopped")
    node.destroy_node()
    rclpy.shutdown()