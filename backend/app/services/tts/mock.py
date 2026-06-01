import asyncio
import math
import os
import wave
from uuid import uuid4

import numpy as np

from app.core.config import get_settings
from app.services.tts.base import TTSProvider

settings = get_settings()


class MockTTSProvider(TTSProvider):
    async def synthesize(self, text: str, voice: str = 'default', language: str = 'vi', style: str = 'natural') -> str:
        os.makedirs(settings.tts_output_dir, exist_ok=True)
        filename = f'mock_{uuid4().hex}.wav'
        path = os.path.join(settings.tts_output_dir, filename)
        await asyncio.to_thread(self._write_beep, path)
        return f'{settings.tts_public_prefix}/{filename}'

    def _write_beep(self, path: str):
        sample_rate = 24000
        duration = 0.25
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        audio = (0.1 * np.sin(2 * math.pi * 440 * t) * 32767).astype(np.int16)
        with wave.open(path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())

    async def list_voices(self) -> list[dict]:
        return [{'id': 'default', 'name': 'Mock beep voice'}]
