import io
import json
import os
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pyaudio
import rclpy
import speech_recognition as sr
from ament_index_python.packages import get_package_share_directory
from faster_whisper import WhisperModel
from openwakeword.model import Model as OpenWakeWordModel
from openwakeword.utils import download_models
from rclpy.node import Node
from rcl_interfaces.msg import ParameterDescriptor, ParameterType
from std_msgs.msg import Bool, String


@dataclass
class SttConfig:
    model_path: str
    device: str
    compute_type: str
    language: str
    beam_size: int
    vad_filter: bool
    vad_min_silence_duration_ms: int
    vad_speech_pad_ms: int
    condition_on_previous_text: bool


class JetsonSttNode(Node):
    def __init__(self) -> None:
        super().__init__("jetson_stt_node")

        self.declare_parameter("out_topic", "/dialog/user_text")
        self.declare_parameter("listening_topic", "/dialog/is_listening")
        self.declare_parameter("session_start_topic", "/dialog/session_start")
        self.declare_parameter("session_end_topic", "/dialog/session_end")
        self.declare_parameter("device_id", "jetson")
        self.declare_parameter("model_path", "")
        self.declare_parameter("device", "cuda")
        self.declare_parameter("compute_type", "float16")
        self.declare_parameter("language", "ko")
        self.declare_parameter("beam_size", 1)
        self.declare_parameter("vad_filter", True)
        self.declare_parameter("vad_min_silence_duration_ms", 200)
        self.declare_parameter("vad_speech_pad_ms", 400)
        self.declare_parameter("condition_on_previous_text", False)
        self.declare_parameter("require_cuda", False)

        self.declare_parameter("device_index", 0)
        self.declare_parameter("mic_device_name", "")
        self.declare_parameter("wakeword_models", ["hey_jarvis"])
        self.declare_parameter(
            "wakeword_model_paths",
            [""],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )
        self.declare_parameter("wakeword_framework", "onnx")
        self.declare_parameter("wakeword_threshold", 0.5)
        self.declare_parameter("wakeword_debug_log_sec", 0.0)
        self.declare_parameter("mic_chunk", 1280)
        self.declare_parameter("mic_rate", 16000)
        self.declare_parameter("listen_timeout_sec", 5.0)
        self.declare_parameter("phrase_time_limit_sec", 10.0)
        self.declare_parameter("conversation_timeout_sec", 60.0)
        self.declare_parameter("robot_speaking_topic", "/dialog/is_speaking")
        self.declare_parameter("mqtt_sent_topic", "/dialog/mqtt_conversation_status")
        self.declare_parameter(
            "end_triggers",
            ["종료", "끝", "그만", "멈춰"],
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING_ARRAY),
        )

        self.declare_parameter("enable_wav_prompts", True)
        self.declare_parameter("wakeword_prompt_wav", "")
        self.declare_parameter("end_prompt_wav", "")
        self.declare_parameter("wakeword_prompt_suppress_sec", 0.6)
        self.declare_parameter("end_prompt_suppress_sec", 0.0)
        self.declare_parameter("min_text_len", 2)
        self.declare_parameter("min_avg_logprob", -1.0)
        self.declare_parameter("max_no_speech_prob", 0.6)
        self.declare_parameter("max_compression_ratio", 2.4)

        self.declare_parameter("openwakeword_resource_dir", "")
        self.declare_parameter("openwakeword_auto_download_resources", False)

        self._cfg = SttConfig(
            model_path=str(self.get_parameter("model_path").value),
            device=str(self.get_parameter("device").value),
            compute_type=str(self.get_parameter("compute_type").value),
            language=str(self.get_parameter("language").value),
            beam_size=int(self.get_parameter("beam_size").value),
            vad_filter=bool(self.get_parameter("vad_filter").value),
            vad_min_silence_duration_ms=int(
                self.get_parameter("vad_min_silence_duration_ms").value
            ),
            vad_speech_pad_ms=int(
                self.get_parameter("vad_speech_pad_ms").value
            ),
            condition_on_previous_text=bool(
                self.get_parameter("condition_on_previous_text").value
            ),
        )
        out_topic = str(self.get_parameter("out_topic").value)
        listening_topic = str(self.get_parameter("listening_topic").value)
        session_start_topic = str(self.get_parameter("session_start_topic").value)
        session_end_topic = str(self.get_parameter("session_end_topic").value)

        self._pub = self.create_publisher(String, out_topic, 10)
        self._status_pub = self.create_publisher(Bool, listening_topic, 10)
        self._session_start_pub = self.create_publisher(String, session_start_topic, 10)
        self._session_end_pub = self.create_publisher(String, session_end_topic, 10)

        self._is_robot_speaking: bool = False
        self._prev_is_robot_speaking: bool = False
        self._prev_conversation_active: bool = False
        self._last_interaction_ts: float = 0.0
        self._session_id: Optional[str] = None
        self._conversation_timeout_sec: float = float(
            self.get_parameter("conversation_timeout_sec").value
        )
        self.create_subscription(
            Bool,
            str(self.get_parameter("robot_speaking_topic").value),
            self._on_robot_speaking,
            10,
        )

        self.create_subscription(
            Bool,
            str(self.get_parameter("mqtt_sent_topic").value),
            self._on_mqtt_sent,
            10,
        )

        self._model: Any = None
        self._model_error: Optional[str] = None

        self._stop_event = threading.Event()

        self._p = None
        self._mic_thread = None
        self._oww_model = None
        self._wakeword_key: str = "hey_jarvis"

        self._maybe_load_model()

        self._maybe_init_mic_wakeword()

        self.get_logger().info(
            f"JetsonSttNode started: out={out_topic}, device={self._cfg.device}, compute_type={self._cfg.compute_type}"
        )
        # [LOG] Startup parameters for runtime debugging.
        self.get_logger().info(
            f"JetsonSttNode params: robot_speaking_topic={str(self.get_parameter('robot_speaking_topic').value)}, mqtt_sent_topic={str(self.get_parameter('mqtt_sent_topic').value)}, conversation_timeout_sec={self._conversation_timeout_sec}"
        )

        self.get_logger().info(
            f"JetsonSttNode wav_prompts: enable={bool(self.get_parameter('enable_wav_prompts').value)} wakeword_prompt_wav={str(self.get_parameter('wakeword_prompt_wav').value)} end_prompt_wav={str(self.get_parameter('end_prompt_wav').value)}"
        )

        mic_index, mic_name, mic_device_name, mic_total, mic_err = self._resolve_mic_device()
        if mic_err:
            self.get_logger().info(
                f"mic_config device_index={mic_index} requested_name={mic_device_name} name_lookup_failed={mic_err}"
            )
        else:
            self.get_logger().info(
                f"mic_config device_index={mic_index} name={mic_name} total_devices={mic_total} requested_name={mic_device_name}"
            )

    def _publish_session_start(self) -> None:
        if not self._session_id:
            self._session_id = str(uuid.uuid4())
        payload = {
            "event": "start",
            "session_id": self._session_id,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        msg = String()
        msg.data = json.dumps(payload, ensure_ascii=False)
        self._session_start_pub.publish(msg)

    def _publish_session_end(self) -> None:
        payload = {
            "event": "end",
            "session_id": self._session_id,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        msg = String()
        msg.data = json.dumps(payload, ensure_ascii=False)
        self._session_end_pub.publish(msg)
        self._session_id = None

    def _resolve_mic_device(
        self,
    ) -> tuple[int, str, str, int, Optional[str]]:
        mic_index = int(self.get_parameter("device_index").value)
        mic_device_name = str(self.get_parameter("mic_device_name").value or "").strip()
        try:
            mic_names = sr.Microphone.list_microphone_names()
            if mic_device_name:
                for i, n in enumerate(mic_names):
                    if mic_device_name.lower() in str(n).lower():
                        mic_index = i
                        break
            mic_name = (
                mic_names[mic_index]
                if 0 <= mic_index < len(mic_names)
                else "(default)"
            )
            return mic_index, mic_name, mic_device_name, len(mic_names), None
        except Exception as e:
            return mic_index, "(unknown)", mic_device_name, 0, str(e)

    def destroy_node(self) -> bool:
        self._stop_event.set()
        try:
            if self._mic_thread is not None:
                self._mic_thread.join(timeout=2.0)
        except Exception:
            pass
        try:
            if self._p is not None:
                self._p.terminate()
        except Exception:
            pass
        return super().destroy_node()

    def _set_listening(self, is_listening: bool) -> None:
        try:
            self._status_pub.publish(Bool(data=bool(is_listening)))
        except Exception:
            pass

    def _models_base_dir(self) -> Optional[Path]:
        # Prefer installed package share (ament index). When packages are built
        # with editable/symlink installs, large asset directories may not be
        # populated under install/. In that case, fall back to the source tree.
        try:
            share_dir = get_package_share_directory("kids_stt_ros")
            p = (Path(share_dir) / "models").resolve()
            if p.is_dir():
                try:
                    if any(p.rglob("*") ):
                        return p
                except Exception:
                    return p
        except Exception:
            pass

        try:
            # .../src/kids_stt_ros/kids_stt_ros/jetson_stt_node.py
            #            ^ package root
            pkg_root = Path(__file__).resolve().parents[1]
            p = (pkg_root / "models").resolve()
            if p.is_dir():
                return p
        except Exception:
            pass

        return None

    def _maybe_init_mic_wakeword(self) -> None:
        if self._oww_model is not None:
            return

        wakeword_model_paths = self.get_parameter("wakeword_model_paths").value
        wakeword_models = self.get_parameter("wakeword_models").value

        wakeword_framework = str(
            self.get_parameter("wakeword_framework").value
        )

        resolved_models: list[str] = []
        if isinstance(wakeword_model_paths, list) and wakeword_model_paths:
            base_dir = self._models_base_dir() or (Path(get_package_share_directory("kids_stt_ros")) / "models")
            for p in wakeword_model_paths:
                if not isinstance(p, str) or not p.strip():
                    continue
                path = Path(p)
                if not path.is_absolute():
                    path = base_dir / path
                path = path.resolve()
                if path.is_dir():
                    onnx_files = sorted(path.glob("*.onnx"))
                    if onnx_files:
                        resolved_models.extend([str(x.resolve()) for x in onnx_files])
                    else:
                        resolved_models.append(str(path))
                else:
                    resolved_models.append(str(path))
        if not resolved_models:
            if not isinstance(wakeword_models, list) or not wakeword_models:
                resolved_models = ["hey_jarvis"]
            else:
                resolved_models = [
                    str(x) for x in wakeword_models if isinstance(x, str) and x
                ]

        try:
            if resolved_models and isinstance(resolved_models[0], str):
                m0 = str(resolved_models[0])
                if "/" in m0 or m0.endswith(".onnx") or m0.endswith(".tflite"):
                    self._wakeword_key = Path(m0).stem
                else:
                    self._wakeword_key = m0
        except Exception:
            self._wakeword_key = "hey_jarvis"

        self.get_logger().info(
            f"openWakeWord resolved_models={resolved_models} framework={wakeword_framework}"
        )
        self.get_logger().info(f"openWakeWord wakeword_key={self._wakeword_key}")

        oww_kwargs: dict = {}
        if wakeword_framework == "onnx":
            resource_dir = str(
                self.get_parameter("openwakeword_resource_dir").value
                or ""
            ).strip()
            if resource_dir:
                resource_dir_path = Path(resource_dir).expanduser()
                melspec = resource_dir_path / "melspectrogram.onnx"
                embed = resource_dir_path / "embedding_model.onnx"
                if melspec.exists() and embed.exists():
                    oww_kwargs["melspec_model_path"] = str(melspec)
                    oww_kwargs["embedding_model_path"] = str(embed)

            if not oww_kwargs:
                # openWakeWord looks for these files inside its own package resources.
                # Some installs omit package data; optionally download into a user-provided directory.
                auto_dl = bool(
                    self.get_parameter(
                        "openwakeword_auto_download_resources"
                    ).value
                )
                if auto_dl:
                    target = (
                        Path(resource_dir).expanduser()
                        if resource_dir
                        else (Path.home() / ".cache" / "openwakeword" / "models")
                    )
                    target.mkdir(parents=True, exist_ok=True)
                    # [LOG] Inform about one-time download of openWakeWord resources.
                    self.get_logger().info(
                        f"Downloading openWakeWord resources to {str(target)}"
                    )
                    download_models(target_directory=str(target))
                    melspec = target / "melspectrogram.onnx"
                    embed = target / "embedding_model.onnx"
                    if melspec.exists() and embed.exists():
                        oww_kwargs["melspec_model_path"] = str(melspec)
                        oww_kwargs["embedding_model_path"] = str(embed)

        try:
            self.get_logger().info("Loading openWakeWord model")
            self._oww_model = OpenWakeWordModel(
                wakeword_models=resolved_models,
                inference_framework=wakeword_framework,
                **oww_kwargs,
            )
        except Exception as e:
            self.get_logger().error(f"failed to load openWakeWord model: {e}")
            self._oww_model = None
            return

        try:
            self._p = pyaudio.PyAudio()
        except Exception as e:
            self.get_logger().error(f"failed to init PyAudio: {e}")
            self._p = None
            return

        self._mic_thread = threading.Thread(target=self._mic_loop, daemon=True)
        self._mic_thread.start()
        self.get_logger().info("mic_loop_thread_started")

    def _on_robot_speaking(self, msg: Bool) -> None:
        now = time.time()
        is_speaking = bool(msg.data)
        self._prev_is_robot_speaking = self._is_robot_speaking
        self._is_robot_speaking = is_speaking

        # [LOG] Robot speaking state transition.
        if self._is_robot_speaking != self._prev_is_robot_speaking:
            self.get_logger().info(
                f"robot_speaking={self._is_robot_speaking}"
            )

        # Start the conversation window when robot finishes speaking.
        if self._prev_is_robot_speaking and not self._is_robot_speaking:
            self._last_interaction_ts = now
            # [LOG] Conversation window start (robot finished speaking).
            self.get_logger().info(
                f"conversation_window_start timeout_sec={self._conversation_timeout_sec}"
            )

    def _on_mqtt_sent(self, msg: Bool) -> None:
        if not bool(getattr(msg, "data", False)):
            return
        now = time.time()
        self._last_interaction_ts = now
        self.get_logger().info(
            f"conversation_window_extend source=mqtt_sent timeout_sec={self._conversation_timeout_sec}"
        )

    def _play_wav_async(self, wav_path: str) -> None:
        if not bool(self.get_parameter("enable_wav_prompts").value):
            return
        path = str(wav_path or "").strip()
        if not path:
            return
        if not os.path.isabs(path):
            try:
                share_dir = get_package_share_directory("kids_stt_ros")
                resolved = (Path(share_dir) / path).resolve()
                if resolved.exists():
                    path = str(resolved)
                else:
                    try:
                        pkg_root = Path(__file__).resolve().parents[1]
                        alt = (pkg_root / path).resolve()
                        path = str(alt)
                    except Exception:
                        path = str(resolved)
            except Exception:
                return

        if not os.path.exists(path):
            self.get_logger().warning(f"wav_prompt_missing path={path}")
            return

        def _run() -> None:
            for cmd in (["aplay", "-q", path], ["paplay", path]):
                try:
                    p = subprocess.Popen(
                        cmd,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    p.wait(timeout=10.0)
                    return
                except FileNotFoundError:
                    continue
                except Exception:
                    return

        threading.Thread(target=_run, daemon=True).start()

    def _is_end_trigger(self, text: str) -> bool:
        t = str(text or "").strip().lower()
        if not t:
            return False
        triggers = self.get_parameter("end_triggers").value
        if not isinstance(triggers, list):
            return False
        for x in triggers:
            if not isinstance(x, str):
                continue
            k = x.strip().lower()
            if k and k in t:
                return True
        return False

    def _force_end_conversation(self, *, reason: str) -> None:
        self.get_logger().info(f"conversation_force_end reason={reason}")
        self._play_wav_async(str(self.get_parameter("end_prompt_wav").value))
        try:
            d = float(self.get_parameter("end_prompt_suppress_sec").value)
            if d > 0.0:
                time.sleep(d)
        except Exception:
            pass
        if self._session_id is not None:
            self._publish_session_end()
        self._last_interaction_ts = 0.0
        self._prev_conversation_active = False

    def _publish_text(self, text: str) -> None:
        t = str(text or "").strip()
        if not t:
            return
        out = {
            "request_id": str(uuid.uuid4()),
            "device_id": str(self.get_parameter("device_id").value),
            "text": t,
        }
        self._pub.publish(String(data=json.dumps(out, ensure_ascii=False)))
        # [LOG] What STT published upstream.
        self.get_logger().info(f"published_text len={len(t)} text={t}")

    def _mic_loop(self) -> None:
        if self._p is None or self._oww_model is None:
            return
        mic_index, _mic_name, _mic_device_name, _mic_total, _mic_err = self._resolve_mic_device()
        chunk = int(self.get_parameter("mic_chunk").value)
        rate = int(self.get_parameter("mic_rate").value)
        threshold = float(self.get_parameter("wakeword_threshold").value)
        debug_log_sec = float(self.get_parameter("wakeword_debug_log_sec").value)

        use_default_mic = mic_index < 0

        oww_rate = 16000
        downsample_step = 0
        if rate != oww_rate:
            if rate % oww_rate == 0:
                downsample_step = int(rate // oww_rate)
            else:
                self.get_logger().warning(
                    f"mic_rate {rate} not divisible by {oww_rate}; openWakeWord expects {oww_rate}Hz. Consider setting mic_rate=48000 or 16000."
                )

        def _open_stream():
            kwargs = {
                "format": pyaudio.paInt16,
                "channels": 1,
                "rate": rate,
                "input": True,
                "frames_per_buffer": chunk,
            }
            if not use_default_mic:
                kwargs["input_device_index"] = mic_index
            return self._p.open(
                **kwargs,
            )

        def _close_stream(s):
            if s is None:
                return
            try:
                s.stop_stream()
            except Exception:
                pass
            try:
                s.close()
            except Exception:
                pass

        stream = None
        try:
            stream = _open_stream()
        except Exception as e:
            self.get_logger().error(f"failed to open microphone: {e}")
            return

        self.get_logger().info(
            f"mic_stream_opened device_index={mic_index} use_default={use_default_mic} rate={rate} chunk={chunk}"
        )
        if downsample_step > 0:
            self.get_logger().info(
                f"wakeword_resample enabled from {rate}Hz to {oww_rate}Hz step={downsample_step}"
            )

        default_wakeword_key = str(self._wakeword_key or "hey_jarvis")
        last_debug_ts = 0.0

        min_text_len = int(self.get_parameter("min_text_len").value)

        def _reopen_stream_with_retry() -> Optional[Any]:
            for i in range(5):
                try:
                    return _open_stream()
                except Exception as e:
                    self.get_logger().error(
                        f"failed to reopen microphone (attempt {i + 1}/5): {e}"
                    )
                    time.sleep(0.2)
            return None

        while rclpy.ok() and not self._stop_event.is_set():
            # If robot is speaking, close the wakeword stream to avoid buffer
            # buildup/overflow and to effectively disable mic input.
            if self._is_robot_speaking:
                if stream is not None:
                    _close_stream(stream)
                    stream = None
                time.sleep(0.1)
                continue

            now = time.time()
            conversation_active = self._last_interaction_ts > 0.0 and (
                now - self._last_interaction_ts
            ) < float(self._conversation_timeout_sec)

            # [LOG] Conversation window transitions (avoid spamming logs).
            if conversation_active != self._prev_conversation_active:
                if conversation_active:
                    self._publish_session_start()
                else:
                    if self._session_id is not None:
                        self._publish_session_end()
                self._prev_conversation_active = conversation_active
                self.get_logger().info(
                    f"conversation_active={conversation_active}"
                )

            if conversation_active:
                if stream is not None:
                    _close_stream(stream)
                    stream = None
                time.sleep(0.2)

                self._set_listening(True)
                # [LOG] STT listen start (conversation mode).
                self.get_logger().info("listening_start mode=conversation")
                text = self._record_and_transcribe()
                # [LOG] STT listen end (conversation mode).
                self.get_logger().info(
                    f"listening_end mode=conversation text_len={len((text or '').strip())}"
                )
                self._set_listening(False)

                if isinstance(text, str) and len(text.strip()) >= min_text_len:
                    if self._is_end_trigger(text):
                        self._force_end_conversation(reason="end_trigger")
                        time.sleep(0.2)
                        continue
                    self._publish_text(text)

                time.sleep(0.2)
                continue

            if stream is None:
                time.sleep(0.2)
                stream = _reopen_stream_with_retry()
                continue

            try:
                data = stream.read(chunk, exception_on_overflow=False)
            except Exception as e:
                self.get_logger().error(f"mic read error: {e}")
                time.sleep(0.2)
                continue

            audio_np = np.frombuffer(data, dtype=np.int16)
            if downsample_step > 1 and audio_np.size >= downsample_step:
                audio_np = audio_np[::downsample_step]
            pred = self._oww_model.predict(audio_np)
            best_key = default_wakeword_key
            best_score = 0.0
            keys: list[str] = []
            if isinstance(pred, dict):
                try:
                    keys = [str(k) for k in pred.keys()]
                except Exception:
                    keys = []
                for k, v in pred.items():
                    try:
                        s = float(v)
                    except Exception:
                        continue
                    if s > best_score:
                        best_score = s
                        best_key = str(k)
            if debug_log_sec > 0.0:
                now_ts = time.time()
                if now_ts - last_debug_ts >= debug_log_sec:
                    last_debug_ts = now_ts
                    self.get_logger().info(
                        f"wakeword_score key={best_key} score={best_score:.3f} threshold={threshold:.3f} keys={sorted(keys)}"
                    )
            if best_score <= threshold:
                continue

            # [LOG] Wakeword hit with score.
            self.get_logger().info(
                f"wakeword_detected key={best_key} score={best_score:.3f} threshold={threshold:.3f}"
            )

            self._play_wav_async(str(self.get_parameter("wakeword_prompt_wav").value))

            try:
                d = float(self.get_parameter("wakeword_prompt_suppress_sec").value)
                if d > 0.0:
                    time.sleep(d)
            except Exception:
                pass

            _close_stream(stream)
            stream = None
            time.sleep(0.2)

            self._set_listening(True)
            # [LOG] STT listen start (wakeword mode).
            self.get_logger().info("listening_start mode=wakeword")
            text = self._record_and_transcribe()
            # [LOG] STT listen end (wakeword mode).
            self.get_logger().info(
                f"listening_end mode=wakeword text_len={len((text or '').strip())}"
            )
            self._set_listening(False)

            if isinstance(text, str) and len(text.strip()) >= min_text_len:
                if self._is_end_trigger(text):
                    self._force_end_conversation(reason="end_trigger")
                    time.sleep(0.2)
                    stream = _reopen_stream_with_retry()
                    try:
                        self._oww_model.reset()
                    except Exception:
                        pass
                    continue
                self._publish_text(text)

            time.sleep(0.2)
            stream = _reopen_stream_with_retry()

            try:
                self._oww_model.reset()
            except Exception:
                pass

        _close_stream(stream)

    def _record_and_transcribe(self) -> str:
        mic_index, mic_name, _mic_device_name, _mic_total, _mic_err = self._resolve_mic_device()
        rate = int(self.get_parameter("mic_rate").value)
        listen_timeout_sec = float(
            self.get_parameter("listen_timeout_sec").value
        )
        phrase_time_limit_sec = float(
            self.get_parameter("phrase_time_limit_sec").value
        )

        r = sr.Recognizer()
        try:
            if mic_index < 0:
                mic_ctx = sr.Microphone(sample_rate=rate)
            else:
                mic_ctx = sr.Microphone(device_index=mic_index, sample_rate=rate)
            with mic_ctx as source:
                # [LOG] SpeechRecognition recording start.
                self.get_logger().info(
                    f"record_start device_index={mic_index} device_name={mic_name} rate={rate} timeout={listen_timeout_sec} phrase_time_limit={phrase_time_limit_sec}"
                )
                r.adjust_for_ambient_noise(source, duration=0.5)
                audio = r.listen(
                    source,
                    timeout=listen_timeout_sec,
                    phrase_time_limit=phrase_time_limit_sec,
                )
                wav_data = audio.get_wav_data()
                # [LOG] SpeechRecognition recording end.
                self.get_logger().info(
                    f"record_end wav_bytes={len(wav_data)}"
                )
        except Exception as e:
            self.get_logger().error(f"record error: {e}")
            return ""

        text = self._transcribe_wav_bytes(wav_data)
        t = str(text or "").strip()
        self.get_logger().info(f"stt_text len={len(t)} text={t}")
        return t

    def _transcribe_wav_bytes(self, wav_bytes: bytes) -> str:
        self._maybe_load_model()
        if self._model is None:
            return ""
        audio_io = io.BytesIO(wav_bytes)
        try:
            audio_io.seek(0)
            vad_parameters = {
                "min_silence_duration_ms": self._cfg.vad_min_silence_duration_ms,
                "speech_pad_ms": self._cfg.vad_speech_pad_ms,
            }
            segments, _info = self._model.transcribe(
                audio_io,
                language=self._cfg.language,
                beam_size=self._cfg.beam_size,
                vad_filter=self._cfg.vad_filter,
                vad_parameters=vad_parameters,
                condition_on_previous_text=self._cfg.condition_on_previous_text,
            )
            texts = []
            min_avg_logprob = float(self.get_parameter("min_avg_logprob").value)
            max_no_speech_prob = float(self.get_parameter("max_no_speech_prob").value)
            max_compression_ratio = float(
                self.get_parameter("max_compression_ratio").value
            )
            for s in segments:
                avg_logprob = getattr(s, "avg_logprob", None)
                no_speech_prob = getattr(s, "no_speech_prob", None)
                compression_ratio = getattr(s, "compression_ratio", None)

                if isinstance(avg_logprob, (int, float)) and avg_logprob < min_avg_logprob:
                    continue
                if (
                    isinstance(no_speech_prob, (int, float))
                    and no_speech_prob > max_no_speech_prob
                ):
                    continue
                if (
                    isinstance(compression_ratio, (int, float))
                    and compression_ratio > max_compression_ratio
                ):
                    continue

                t = getattr(s, "text", None)
                if isinstance(t, str) and t.strip():
                    texts.append(t.strip())
            return " ".join(texts).strip()
        except Exception as e:
            self.get_logger().error(f"transcribe error: {e}")
            return ""

    def _maybe_load_model(self) -> None:
        if self._model is not None:
            return

        if not self._cfg.model_path:
            if get_package_share_directory is not None:
                try:
                    share_dir = get_package_share_directory("kids_stt_ros")
                    base_models_dir = self._models_base_dir()
                    models_dir = str(base_models_dir) if base_models_dir is not None else os.path.join(share_dir, "models")
                    candidates = [
                        os.path.join(models_dir, "whisper-base-komixv2-bin"),
                        os.path.join(models_dir, "whisper-small-komixv2-bin"),
                    ]
                    for c in candidates:
                        if os.path.isdir(c):
                            self._cfg.model_path = c
                            break
                except Exception:
                    pass

            if not self._cfg.model_path:
                self._model_error = "model_path is empty"
                self.get_logger().error(self._model_error)
                return

        try:
            self._model = WhisperModel(
                self._cfg.model_path,
                device=self._cfg.device,
                compute_type=self._cfg.compute_type,
            )
            self._model_error = None
            self.get_logger().info("Whisper model loaded")
        except Exception as e:
            msg = str(e)
            if (
                str(self._cfg.device).lower() in {"cuda", "gpu"}
                and "not compiled with CUDA support" in msg
            ):
                self._model = None
                self._model_error = msg
                self.get_logger().error(
                    "Whisper CUDA init failed; CPU fallback is disabled. Install a CUDA-enabled ctranslate2/faster-whisper build."
                )
                return

            self._model = None
            self._model_error = msg
            self.get_logger().error(f"failed to load whisper model: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = JetsonSttNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        try:
            rclpy.shutdown()
        except Exception:
            pass
