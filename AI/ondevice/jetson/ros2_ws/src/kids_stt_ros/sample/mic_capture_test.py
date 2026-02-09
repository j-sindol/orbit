import argparse
import wave

import numpy as np
import pyaudio


def _list_devices(p: pyaudio.PyAudio) -> list[dict]:
    devices: list[dict] = []
    count = p.get_device_count()
    for i in range(count):
        try:
            info = p.get_device_info_by_index(i)
        except Exception:
            continue
        devices.append(info)
    return devices


def _pick_device_index(p: pyaudio.PyAudio, device_name: str | None) -> int | None:
    if not device_name:
        return None
    name_l = device_name.lower()
    for info in _list_devices(p):
        try:
            max_in = int(info.get("maxInputChannels", 0) or 0)
            if max_in <= 0:
                continue
            nm = str(info.get("name", ""))
            if name_l in nm.lower():
                return int(info["index"])
        except Exception:
            continue
    return None


def _print_devices(p: pyaudio.PyAudio) -> None:
    for info in _list_devices(p):
        try:
            idx = int(info.get("index"))
            name = str(info.get("name"))
            max_in = int(info.get("maxInputChannels", 0) or 0)
            default_sr = float(info.get("defaultSampleRate", 0.0) or 0.0)
            if max_in <= 0:
                continue
            print(f"{idx}: {name}  (maxInputChannels={max_in}, defaultSampleRate={default_sr})")
        except Exception:
            continue


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device-index", type=int, default=None)
    ap.add_argument("--device-name", type=str, default=None)
    ap.add_argument("--rate", type=int, default=48000)
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--chunk", type=int, default=1024)
    ap.add_argument("--out", type=str, default="/tmp/mic_test.wav")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    p = pyaudio.PyAudio()
    try:
        if args.list:
            _print_devices(p)
            return

        device_index = args.device_index
        if device_index is None:
            device_index = _pick_device_index(p, args.device_name)

        stream_kwargs = {
            "format": pyaudio.paInt16,
            "channels": 1,
            "rate": int(args.rate),
            "input": True,
            "frames_per_buffer": int(args.chunk),
        }
        if device_index is not None and device_index >= 0:
            stream_kwargs["input_device_index"] = int(device_index)

        if "input_device_index" in stream_kwargs:
            info = p.get_device_info_by_index(int(stream_kwargs["input_device_index"]))
            print(
                "using_device: index={} name={} defaultSampleRate={} maxInputChannels={}".format(
                    info.get("index"),
                    info.get("name"),
                    info.get("defaultSampleRate"),
                    info.get("maxInputChannels"),
                )
            )
        else:
            info = p.get_default_input_device_info()
            print(
                "using_default_device: index={} name={} defaultSampleRate={} maxInputChannels={}".format(
                    info.get("index"),
                    info.get("name"),
                    info.get("defaultSampleRate"),
                    info.get("maxInputChannels"),
                )
            )

        stream = p.open(**stream_kwargs)
        try:
            frames: list[bytes] = []
            total_frames = int(args.seconds * args.rate)
            n_chunks = int(np.ceil(total_frames / int(args.chunk)))
            print(f"recording: seconds={args.seconds} rate={args.rate} chunk={args.chunk} chunks={n_chunks}")

            for _ in range(n_chunks):
                data = stream.read(int(args.chunk), exception_on_overflow=False)
                frames.append(data)

        finally:
            try:
                stream.stop_stream()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass

        audio_bytes = b"".join(frames)
        audio_i16 = np.frombuffer(audio_bytes, dtype=np.int16)
        if audio_i16.size:
            audio_f = audio_i16.astype(np.float32)
            rms = float(np.sqrt(np.mean(np.square(audio_f))))
            peak = float(np.max(np.abs(audio_f)))
        else:
            rms = 0.0
            peak = 0.0

        with wave.open(args.out, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(p.get_sample_size(pyaudio.paInt16))
            wf.setframerate(int(args.rate))
            wf.writeframes(audio_bytes)

        print(f"saved_wav: {args.out}")
        print(f"level: rms={rms:.2f} peak={peak:.2f} samples={audio_i16.size}")

    finally:
        try:
            p.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    main()
