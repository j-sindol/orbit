import io
import logging
import os
import sys
import tempfile
import threading
import uuid
import wave
from pathlib import Path
from typing import Optional, Tuple, cast

import numpy as np
import soundfile as sf

from .gpt_sovits_env import tts_debug_enabled, tts_debug_preview
from .gpt_sovits_ref_audio import tts_ref_limits

logger = logging.getLogger(__name__)


class GPTSoVITSLocalEngine:
    """GPT-SoVITS 로컬 엔진 래퍼

    GPT-SoVITS 런타임을 서버 코드에서 직접 호출하기 위한 래퍼 클래스.

    - runtime/model_root 경로 해석
    - upstream `GPT_SoVITS.TTS_infer_pack.TTS` 초기화
    - reference audio 및 prompt 입력 정규화
    - inference 실행 후 WAV bytes 반환
    """

    def __init__(
        self,
        *,
        model_root: Optional[str] = None,
        preset: str = "v2Pro",
        device: str = "cuda",
        is_half: bool = True,
    ) -> None:
        """엔진 인스턴스 생성

        Args:
            model_root (Optional[str], optional): pretrained asset 루트 경로.
            preset (str, optional): GPT-SoVITS 프리셋/버전명 (예: v2Pro). Defaults to "v2Pro".
            device (str, optional): 실행 디바이스 (예: cuda/cpu). Defaults to "cuda".
            is_half (bool, optional): half precision 사용 여부. Defaults to True.
        """

        self.model_root = model_root
        self.preset = preset
        self.device = device
        self.is_half = is_half

        self._tts = None
        self._lock = threading.Lock()

        self._resolved_model_root: Optional[Path] = None
        self._resolved_pretrained_root: Optional[Path] = None

        self._last_error: Optional[str] = None

        self._ref_wav_cache: Optional[Path] = None

    def _resolve_model_root(self) -> Path:
        """pretrained asset 루트 경로 해석

        Returns:
            Path: 해석된 model_root 경로
        """

        if not self.model_root:
            server_root = Path(__file__).resolve().parents[3]
            return (server_root / "resources" / "tts_module").resolve()
        p = Path(self.model_root)
        if p.is_absolute():
            return p.resolve()
        server_root = Path(__file__).resolve().parents[3]
        return (server_root / p).resolve()

    def load_model(self) -> None:
        """GPT-SoVITS 모델 로드 및 TTS 객체 초기화

        - sys.path 보정 (repo 상대 import 대응)
        - pretrained asset 경로 체크
        - NLTK/fast_langdetect 캐시 준비(가능한 범위)

        Raises:
            FileNotFoundError: runtime 또는 필수 pretrained asset이 없을 때
            ImportError: upstream TTS import 실패 시
        """

        try:
            runtime_code_root = (
                Path(__file__).resolve().parent / "gpt_sovits_runtime"
            ).resolve()
            model_root = self._resolve_model_root()
            self._resolved_model_root = model_root

            if not runtime_code_root.exists():
                raise FileNotFoundError(
                    "GPT-SoVITS runtime not found: " f"{runtime_code_root}"
                )

            gpt_sovits_pkg_root = (runtime_code_root / "GPT_SoVITS").resolve()
            if not gpt_sovits_pkg_root.exists():
                raise FileNotFoundError(
                    "GPT_SoVITS package folder not found under: "
                    f"{runtime_code_root}"
                )

            # Some GPT-SoVITS modules rely on repo-relative imports.
            # - `sv.py` expects `ERes2NetV2` to be importable from `GPT_SoVITS/eres2net`.
            # - Many files import `tools.*` which lives under the repo root `tools/`.
            eres2net_root = (gpt_sovits_pkg_root / "eres2net").resolve()
            tools_root = (runtime_code_root / "tools").resolve()

            # GPT-SoVITS codebase uses some top-level imports like `from AR...`.
            # To make those resolvable regardless of server cwd, ensure both
            # runtime_code_root and runtime_code_root/GPT_SoVITS are on sys.path.
            for p in (
                runtime_code_root,
                gpt_sovits_pkg_root,
                eres2net_root,
                tools_root,
            ):
                sp = str(p)
                if sp not in sys.path:
                    sys.path.insert(0, sp)

            try:
                from GPT_SoVITS.TTS_infer_pack.TTS import TTS  # type: ignore
            except Exception as e:  # pragma: no cover
                raise ImportError(
                    f"Failed to import GPT-SoVITS TTS from {runtime_code_root}: {e}"
                ) from e

            # model_root can be either:
            # - <...>/resources/tts_module
            # - <...>/resources/tts_module/pretrained_models
            candidate_pretrained = model_root
            if (model_root / "GPT_SoVITS" / "pretrained_models").exists():
                candidate_pretrained = (
                    model_root / "GPT_SoVITS" / "pretrained_models"
                ).resolve()
            elif (
                model_root.name != "pretrained_models"
                and (model_root / "pretrained_models").exists()
            ):
                candidate_pretrained = (
                    model_root / "pretrained_models"
                ).resolve()

            pretrained_root = candidate_pretrained.resolve()
            self._resolved_pretrained_root = pretrained_root

            (pretrained_root / "fast_langdetect").mkdir(
                parents=True, exist_ok=True
            )

            try:
                import nltk

                nltk_dir = (pretrained_root / "nltk_data").resolve()
                nltk_dir.mkdir(parents=True, exist_ok=True)

                os.environ["NLTK_DATA"] = str(nltk_dir)
                if str(nltk_dir) not in nltk.data.path:
                    nltk.data.path.insert(0, str(nltk_dir))

                def _ensure(resource_path: str, download_name: str) -> None:
                    try:
                        nltk.data.find(resource_path)
                        return
                    except LookupError:
                        pass

                    nltk.download(
                        download_name,
                        download_dir=str(nltk_dir),
                        quiet=True,
                    )

                    # If download failed (e.g., no network), surface a clear error.
                    nltk.data.find(resource_path)

                _ensure(
                    "taggers/averaged_perceptron_tagger_eng",
                    "averaged_perceptron_tagger_eng",
                )
                _ensure("corpora/cmudict", "cmudict")
            except Exception as e:
                logger.warning(
                    "NLTK resource preparation skipped due to error: %s",
                    e,
                    exc_info=tts_debug_enabled(),
                )

            vits_filename = (
                "s2Gv2ProPlus.pth" if "Plus" in self.preset else "s2Gv2Pro.pth"
            )
            preset_dir = (pretrained_root / self.preset).resolve()
            required_paths = [
                pretrained_root / "s1v3.ckpt",
                preset_dir / vits_filename,
                pretrained_root / "chinese-hubert-base",
                pretrained_root / "chinese-roberta-wwm-ext-large",
                pretrained_root / "sv" / "pretrained_eres2netv2w24s4ep4.ckpt",
            ]
            missing = [str(p) for p in required_paths if not p.exists()]
            if missing:
                raise FileNotFoundError(
                    "Missing GPT-SoVITS pretrained assets: "
                    + ", ".join(missing)
                )
            configs = {
                "custom": {
                    "device": self.device,
                    "is_half": bool(self.is_half),
                    "version": self.preset,
                    "t2s_weights_path": str(
                        (pretrained_root / "s1v3.ckpt").resolve()
                    ),
                    "vits_weights_path": str(
                        (preset_dir / vits_filename).resolve()
                    ),
                    "cnhuhbert_base_path": str(
                        (pretrained_root / "chinese-hubert-base").resolve()
                    ),
                    "bert_base_path": str(
                        (
                            pretrained_root / "chinese-roberta-wwm-ext-large"
                        ).resolve()
                    ),
                }
            }

            with self._lock:
                prev_cwd = os.getcwd()
                try:
                    # Avoid cwd-dependent relative paths during initialization.
                    # Keep cwd at a stable root (prefer the parent of pretrained_models).
                    runtime_root = (
                        pretrained_root.parent
                        if pretrained_root.name == "pretrained_models"
                        else model_root
                    )
                    os.chdir(str(runtime_root))

                    # Patch GPT-SoVITS speaker verification model path to absolute.
                    # `GPT_SoVITS/sv.py` hardcodes a relative path that depends on cwd.
                    import sv  # type: ignore

                    sv.sv_path = str(
                        (
                            pretrained_root
                            / "sv"
                            / "pretrained_eres2netv2w24s4ep4.ckpt"
                        ).resolve()
                    )

                    self._tts = TTS(configs)
                finally:
                    os.chdir(prev_cwd)
                self._last_error = None
        except Exception as e:
            self._last_error = str(e)
            raise

    def _default_ref(self) -> Tuple[str, str, str]:
        """기본 reference 설정 반환

        Returns:
            Tuple[str, str, str]: (ref_audio_path, prompt_text, prompt_lang)
        """

        server_root = Path(__file__).resolve().parents[3]
        ref_audio = (server_root / "test" / "sample.wav").resolve()
        return (
            str(ref_audio),
            "파리는 19세기에 뛰어난 도시교육의 훌륭한 산물이지만 파리의 음악과 예술극장이 그러한 것처럼 건축물도 중세풍에서부터 아방가르드적인 것 아니 아방가르",
            "all_ko",
        )

    def _prepare_reference_wav(
        self,
        reference_wav_path: str,
        *,
        min_sec: float = 3.0,
        max_sec: float = 10.0,
    ) -> Tuple[str, float, float]:
        """reference wav 검증 및 길이 보정(trim/pad)

        reference audio 길이가 [min_sec, max_sec] 범위를 벗어나면:
        - max_sec 초과: 앞부분을 max_sec까지 trim
        - min_sec 미만: 뒤를 0으로 pad

        Args:
            reference_wav_path (str): reference wav 경로
            min_sec (float, optional): 최소 길이(초). Defaults to 3.0.
            max_sec (float, optional): 최대 길이(초). Defaults to 10.0.

        Returns:
            Tuple[str, float, float]:
                - resolved_wav_path (str): 원본 또는 임시 캐시 wav 경로
                - original_dur (float): 원본 길이(초)
                - final_dur (float): 보정 후 길이(초)

        Raises:
            FileNotFoundError: reference 파일이 없을 때
            RuntimeError: samplerate 등 오디오 정보가 비정상일 때
        """

        p = Path(reference_wav_path)
        if not p.exists():
            raise FileNotFoundError(f"Reference wav not found: {p}")

        info = sf.info(str(p))
        if info.samplerate <= 0:
            raise RuntimeError(f"Invalid reference wav samplerate: {p}")

        original_dur = float(info.frames) / float(info.samplerate)
        if min_sec <= original_dur <= max_sec:
            return str(p), original_dur, original_dur

        audio, sr = sf.read(str(p), dtype="float32", always_2d=True)
        if audio.shape[1] > 1:
            audio = audio.mean(axis=1)
        else:
            audio = audio[:, 0]

        min_samples = int(min_sec * sr)
        max_samples = int(max_sec * sr)
        if audio.shape[0] > max_samples:
            audio = audio[:max_samples]
        elif audio.shape[0] < min_samples:
            audio = np.pad(audio, (0, min_samples - audio.shape[0]))

        cache_path = (
            Path(tempfile.gettempdir()) / f"gpt_sovits_ref_{uuid.uuid4()}.wav"
        )
        sf.write(str(cache_path), audio, sr, subtype="PCM_16")
        self._ref_wav_cache = cache_path
        final_dur = (
            float(audio.shape[0]) / float(sr) if sr > 0 else original_dur
        )
        return str(cache_path), original_dur, final_dur

    def synthesize_wav_bytes(
        self,
        text: str,
        *,
        reference_wav_path: Optional[str] = None,
        prompt_text: Optional[str] = None,
        prompt_lang: Optional[str] = None,
        text_lang: Optional[str] = None,
        top_p: float = 1.0,
        temperature: float = 1.0,
        repetition_penalty: float = 1.35,
        seed: int = -1,
        speed_factor: float = 1.0,
    ) -> bytes:
        """텍스트를 음성으로 합성하여 WAV bytes 반환

        Args:
            text (str): 합성할 텍스트
            reference_wav_path (Optional[str], optional): reference wav 경로
            prompt_text (Optional[str], optional): reference 텍스트(prompt). None이면 기본값 사용
            prompt_lang (Optional[str], optional): prompt 언어. None이면 기본값 사용
            text_lang (Optional[str], optional): text 언어. None이면 기본값("all_ko") 사용
            top_p (float, optional): sampling top_p. Defaults to 1.0.
            temperature (float, optional): sampling temperature. Defaults to 1.0.
            repetition_penalty (float, optional): repetition penalty. Defaults to 1.35.
            seed (int, optional): seed. Defaults to -1.
            speed_factor (float, optional): speed factor. Defaults to 1.0.

        Returns:
            bytes: WAV 바이너리 데이터
        """

        if self._tts is None:
            self.load_model()

        if self._tts is None:
            raise RuntimeError(
                "GPT-SoVITS model is not loaded"
                + (
                    f" (last_error={self._last_error})"
                    if self._last_error
                    else ""
                )
            )

        model_root = self._resolved_model_root or self._resolve_model_root()
        pretrained_root = self._resolved_pretrained_root

        ref_wav, ref_text, ref_lang = self._default_ref()
        resolved_ref = reference_wav_path or ref_wav
        ref_min_sec, ref_max_sec = tts_ref_limits()
        resolved_ref, *_ = self._prepare_reference_wav(
            resolved_ref,
            min_sec=ref_min_sec,
            max_sec=ref_max_sec,
        )
        resolved_prompt_text = (
            prompt_text if prompt_text is not None else ref_text
        )

        resolved_prompt_lang = prompt_lang or ref_lang
        resolved_text_lang = text_lang or "all_ko"

        if tts_debug_enabled():
            print("[GPT-SoVITS][debug] ref_audio_path=", resolved_ref)
            print("[GPT-SoVITS][debug] prompt_lang=", resolved_prompt_lang)
            print(
                "[GPT-SoVITS][debug] prompt_text_preview=",
                tts_debug_preview(resolved_prompt_text),
            )
            print("[GPT-SoVITS][debug] text_lang=", resolved_text_lang)
            print("[GPT-SoVITS][debug] text_preview=", tts_debug_preview(text))

        with self._lock:
            prev_cwd = os.getcwd()
            try:
                runtime_root = (
                    model_root.parent
                    if model_root.name == "pretrained_models"
                    else model_root
                )
                os.chdir(str(runtime_root))

                if pretrained_root is not None:
                    try:
                        import fast_langdetect

                        cache_dir = (
                            pretrained_root / "fast_langdetect"
                        ).resolve()
                        cache_dir.mkdir(parents=True, exist_ok=True)
                        fast_langdetect.infer._default_detector = (
                            fast_langdetect.infer.LangDetector(
                                fast_langdetect.infer.LangDetectConfig(
                                    cache_dir=cache_dir
                                )
                            )
                        )
                    except Exception as e:
                        if tts_debug_enabled():
                            logger.debug(
                                "fast_langdetect initialization skipped: %s",
                                e,
                                exc_info=True,
                            )

                run_inputs = {
                    "text": text,
                    "text_lang": resolved_text_lang,
                    "ref_audio_path": resolved_ref,
                    "prompt_text": resolved_prompt_text,
                    "prompt_lang": resolved_prompt_lang,
                    "top_p": float(top_p),
                    "temperature": float(temperature),
                    "repetition_penalty": float(repetition_penalty),
                    "seed": int(seed),
                    "speed_factor": float(speed_factor),
                    "streaming_mode": False,
                    "return_fragment": False,
                }

                run_result = self._tts.run(run_inputs)

                # GPT-SoVITS TTS.run is implemented as a generator (yields (sr, audio)).
                # Some forks may return a plain tuple, so handle both.
                if isinstance(run_result, tuple) and len(run_result) == 2:
                    sr, audio = run_result
                else:
                    gen = run_result
                    try:
                        sr, audio = next(gen)
                    finally:
                        try:
                            gen.close()
                        except Exception as e:
                            if tts_debug_enabled():
                                logger.debug(
                                    "Failed to close GPT-SoVITS generator: %s",
                                    e,
                                    exc_info=True,
                                )

                if tts_debug_enabled():
                    try:
                        dur = float(len(audio)) / float(sr)
                    except Exception:
                        dur = None
                    print("[GPT-SoVITS][debug] output_sr=", sr)
                    print(
                        "[GPT-SoVITS][debug] output_samples=",
                        getattr(audio, "shape", [len(audio)])[0],
                    )
                    print("[GPT-SoVITS][debug] output_duration_sec=", dur)
            finally:
                os.chdir(prev_cwd)

        audio_arr = np.asarray(audio)
        if audio_arr.ndim == 2 and audio_arr.shape[1] >= 1:
            audio_arr = audio_arr[:, 0]

        if audio_arr.dtype != np.int16:
            if np.issubdtype(audio_arr.dtype, np.floating):
                audio_arr = np.clip(audio_arr, -1.0, 1.0)
                audio_arr = (audio_arr * 32767.0).astype(np.int16)
            else:
                audio_arr = audio_arr.astype(np.int16)

        out = io.BytesIO()
        wf = cast(wave.Wave_write, wave.open(out, "wb"))
        with wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(int(sr))
            wf.writeframes(audio_arr.tobytes())

        return out.getvalue()
