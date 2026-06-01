import os
import wave
from uuid import uuid4

from app.core.config import get_settings

settings = get_settings()


def write_pcm16_wav(pcm_bytes: bytes, sample_rate: int | None = None, prefix: str = 'utterance') -> str:
    sample_rate = sample_rate or settings.sample_rate
    os.makedirs('/tmp/voice', exist_ok=True)
    path = f'/tmp/voice/{prefix}_{uuid4().hex}.wav'
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return path
