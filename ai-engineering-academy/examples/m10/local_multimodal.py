"""Synthetic audio/image pipeline; scripted transcription is not speech recognition."""
from pathlib import Path
import math
import tempfile
import wave
import numpy as np


def transcribe(path):
    """Canned demo transcription keyed by filename, not audio content."""
    return {"demo.wav": "synthetic tone followed by silence"}.get(Path(path).name, "[no scripted transcript]")


def main():
    sample_rate, seconds = 8000, 1
    time = np.arange(sample_rate, dtype=np.float64) / sample_rate
    signal = np.where(time < 0.5, 0.5 * np.sin(2 * math.pi * 440 * time), 0.0)
    pcm = np.round(signal * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "demo.wav"
        with wave.open(str(wav_path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm.tobytes())
        with wave.open(str(wav_path), "rb") as wav:
            frames, rate, channels, width = wav.getnframes(), wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
            decoded = np.frombuffer(wav.readframes(frames), dtype="<i2").astype(np.float64) / 32767
        duration = frames / rate
        print(f"wav_duration_seconds={duration:.2f}; sample_rate_hz={rate}; channels={channels}; bytes_per_sample={width}")
        print(f"wav_bytes={wav_path.stat().st_size}; pcm_bytes_per_second={rate * channels * width}")
        frame_size = 800
        energies = [float(np.mean(decoded[i:i + frame_size] ** 2)) for i in range(0, len(decoded), frame_size)]
        active = ["active" if e > 0.05 else "quiet" for e in energies]
        print(f"frame_energy_labels={active}")
        downsampled = decoded[::4]
        # 4 kHz sampled 3.5 kHz tone aliases below the new 2 kHz Nyquist frequency.
        high = np.sin(2 * math.pi * 3500 * np.arange(160) / 16000)
        decimated = high[::4]
        alias_reference = np.sin(2 * math.pi * 500 * np.arange(len(decimated)) / 4000)
        phase_flipped_reference = np.sin(2 * math.pi * 500 * np.arange(len(decimated)) / 4000 + math.pi)
        print(f"downsample_rate_hz={rate // 4}; samples={len(downsampled)}")
        print(f"alias_max_abs_difference={np.max(np.abs(decimated - alias_reference)):.6f}")
        print(f"alias_phase_flipped_difference={np.max(np.abs(decimated - phase_flipped_reference)):.6f}")
        print(f"scripted_transcript={transcribe(wav_path)}")
        image = np.zeros((4, 4, 3), dtype=np.uint8)
        image[1:3, 1:3, 0] = 255
        flat = image.reshape(-1)
        print(f"image_shape={image.shape}; image_bytes={image.nbytes}; flattened_values={flat.size}")
        print(f"text_model_pipeline=record -> frame_energy -> scripted_transcribe -> text_stage")
        print("recognition_and_voice_quality=not_demonstrated")


if __name__ == "__main__":
    main()
