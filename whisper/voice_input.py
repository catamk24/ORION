"""Voice turn capture that ends shortly after the speaker finishes."""

from __future__ import annotations

import math
import os
import queue
import time
from collections import deque
from pathlib import Path

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel


class VoiceInput:
    SAMPLE_RATE = 16_000
    BLOCK_SIZE = 480  # 30 ms
    SILENCE_SECONDS = 0.60
    SPEECH_CONFIRM_FRAMES = 2
    MAX_UTTERANCE_SECONDS = 25
    MAX_WAIT_SECONDS = 30

    def __init__(self, model_size: str = "small"):
        if model_size not in {"base", "small"}:
            raise ValueError("Modelul vocal trebuie să fie base sau small.")
        model_dir = Path(__file__).resolve().parent.parent / "models" / "whisper"
        model_dir.mkdir(parents=True, exist_ok=True)
        print("Se încarcă modelul de recunoaștere ORION de pe D:...")
        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
            cpu_threads=max(2, min(8, os.cpu_count() or 4)),
            num_workers=1,
            download_root=str(model_dir),
        )

    def listen(self, duration: float | None = None) -> str:
        """Capture one phrase with voice activity detection and a silence cutoff."""
        max_utterance = self.MAX_UTTERANCE_SECONDS if duration is None else duration
        if (
            not isinstance(max_utterance, (int, float))
            or isinstance(max_utterance, bool)
            or not 1 <= max_utterance <= 120
        ):
            raise ValueError("Durata maximă trebuie să fie între 1 și 120 de secunde.")

        frames: queue.Queue[np.ndarray] = queue.Queue()
        pre_roll: deque[np.ndarray] = deque(maxlen=10)

        def callback(indata, _frame_count, _time_info, _status):
            frames.put(indata[:, 0].copy())

        print("Te ascult...")
        started_at = time.monotonic()
        speech_started_at = None
        speech_frames = 0
        silent_frames = 0
        noise_samples: list[float] = []
        threshold = 0.008
        audio_frames: list[np.ndarray] = []
        silence_limit = max(
            1, round(self.SILENCE_SECONDS * self.SAMPLE_RATE / self.BLOCK_SIZE)
        )

        with sd.InputStream(
            samplerate=self.SAMPLE_RATE,
            blocksize=self.BLOCK_SIZE,
            channels=1,
            dtype="float32",
            callback=callback,
        ):
            while True:
                elapsed = time.monotonic() - started_at
                if speech_started_at is None and elapsed >= self.MAX_WAIT_SECONDS:
                    return ""
                if (
                    speech_started_at is not None
                    and time.monotonic() - speech_started_at >= max_utterance
                ):
                    break
                try:
                    frame = frames.get(timeout=0.25)
                except queue.Empty:
                    continue

                rms = math.sqrt(float(np.mean(np.square(frame))))
                if speech_started_at is None:
                    pre_roll.append(frame)
                    if len(noise_samples) < 12 and rms < 0.08:
                        noise_samples.append(rms)
                        if len(noise_samples) == 12:
                            threshold = max(
                                0.006,
                                min(0.03, float(np.median(noise_samples)) * 3.0),
                            )
                    speech_frames = speech_frames + 1 if rms >= threshold else 0
                    if speech_frames >= self.SPEECH_CONFIRM_FRAMES:
                        speech_started_at = time.monotonic()
                        audio_frames.extend(pre_roll)
                        silent_frames = 0
                    continue

                audio_frames.append(frame)
                silent_frames = silent_frames + 1 if rms < threshold else 0
                if silent_frames >= silence_limit:
                    break

        if not audio_frames:
            return ""

        print("Se transcrie...")
        audio = np.concatenate(audio_frames)
        segments, _info = self.model.transcribe(
            audio,
            language="ro",
            beam_size=1,
            best_of=1,
            condition_on_previous_text=False,
            vad_filter=False,
            without_timestamps=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
