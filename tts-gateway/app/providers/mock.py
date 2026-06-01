import math
import os
import wave
from uuid import uuid4

from gateway.providers.base import TTSProvider
from gateway.settings import settings


class MockTTSProvider(TTSProvider):
    async def list_voices(self) -> list[dict]:
        return [{'id': 'default', 'name': 'Mock beep'}]

    async def synthesize(self, text: str, voice: str = 'default', language: str = 'vi', style: str = 'natural') -> str:
        os.makedirs(settings.output_dir, exist_ok=True)
        filename = f'mock_{uuid4().hex}.wav'
        path = os.path.join(settings.output_dir, filename)
        sample_rate = 16000
        duration = 0.35
        frames = bytearray()
        for i in range(int(sample_rate * duration)):
            sample = int(math.sin(2 * math.pi * 660 * i / sample_rate) * 0.18 * 32767)
            frames.extend(sample.to_bytes(2, 'little', signed=True))
        with wave.open(path, 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(sample_rate)
            f.writeframes(frames)
        return f'{settings.public_prefix}/{filename}'
