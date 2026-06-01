import numpy as np

from app.core.config import get_settings

settings = get_settings()


class VADService:
    """
    Lightweight energy-based VAD.

    This intentionally avoids silero-vad/torch so the backend image does not pull
    CUDA/NVIDIA packages. Input must be PCM16 mono 16 kHz bytes from the browser
    AudioWorklet.
    """

    def is_speech(self, pcm_bytes: bytes) -> bool:
        if not pcm_bytes:
            return False

        audio = np.frombuffer(pcm_bytes, dtype=np.int16)
        if audio.size == 0:
            return False

        float_audio = audio.astype(np.float32) / 32768.0
        rms = float(np.sqrt(np.mean(float_audio * float_audio)))
        peak = float(np.max(np.abs(float_audio)))

        # RMS catches steady voice. Peak helps catch short word starts.
        return rms >= settings.vad_threshold or peak >= settings.vad_threshold * 4
