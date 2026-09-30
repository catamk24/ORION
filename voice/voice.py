from pathlib import Path
import wave

import sounddevice as sd
from piper import PiperVoice


class VoiceOutput:
    def __init__(self):
        model_path = (
            Path(__file__).parent
            / "models"
            / "ro_RO-lili-high.onnx"
        )

        print("Se incarca vocea ORION...")
        self.voice = PiperVoice.load(str(model_path))

    def speak(self, text):
        if not text.strip():
            return

        print(f"ORION voce: {text}")

        output_path = (
            Path(__file__).parent
            / "orion_response.wav"
        )

        with wave.open(str(output_path), "wb") as wav_file:
            self.voice.synthesize_wav(text, wav_file)

        with wave.open(str(output_path), "rb") as wav_file:
            audio = wav_file.readframes(wav_file.getnframes())
            sample_rate = wav_file.getframerate()

        import numpy as np

        audio = np.frombuffer(audio, dtype=np.int16)

        sd.play(audio, sample_rate)
        sd.wait()