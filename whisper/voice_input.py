
import sounddevice as sd
from faster_whisper import WhisperModel


class VoiceInput:
    def __init__(self):
        print("Se incarca modelul Whisper...")
        self.model = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8"
        )

    def listen(self, duration=5):
        print(f"Vorbeste timp de {duration} secunde...")

        audio = sd.rec(
            int(duration * 16000),
            samplerate=16000,
            channels=1,
            dtype="float32"
        )
        sd.wait()

        audio = audio.flatten()

        print("Se transcrie...")

        segments, info = self.model.transcribe(
            audio,
            language="ro",
            beam_size=5
        )

        text = " ".join(
            segment.text for segment in segments
        ).strip()

        return text