from pathlib import Path
import queue
import re
import threading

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

    def speak(self, text, *, announce=True):
        if not text.strip():
            return

        if announce:
            print(f"ORION voce: {text}")
        for chunk in self.voice.synthesize(text.strip()):
            sd.play(chunk.audio_float_array, samplerate=chunk.sample_rate, blocking=True)


class SentenceSpeaker:
    """Speak completed sentences while the model continues generating."""

    _boundary = re.compile(r"(?<=[.!?])\s+|\n+")

    def __init__(self, voice_output):
        self.voice_output = voice_output
        self.pending = ""
        self.items = queue.Queue()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def _run(self):
        while True:
            item = self.items.get()
            try:
                if item is None:
                    return
                self.voice_output.speak(item, announce=False)
            except Exception as error:
                from core.debug import debug_print

                debug_print(f"[VOICE] TTS failed: {type(error).__name__}: {error!r}")
            finally:
                self.items.task_done()

    def feed(self, text):
        self.pending += text
        while True:
            match = self._boundary.search(self.pending)
            if match:
                sentence = self.pending[:match.end()].strip()
                self.pending = self.pending[match.end():]
                if sentence:
                    self.items.put(sentence)
                continue
            if len(self.pending) > 320:
                split = self.pending.rfind(" ", 0, 320)
                if split > 0:
                    self.items.put(self.pending[:split].strip())
                    self.pending = self.pending[split + 1:]
            break

    def finish(self):
        if self.pending.strip():
            self.items.put(self.pending.strip())
            self.pending = ""
        self.items.join()
        self.items.put(None)
        self.worker.join()
