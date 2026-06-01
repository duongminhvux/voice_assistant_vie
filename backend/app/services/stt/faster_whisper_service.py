import asyncio
from functools import cached_property

from app.core.config import get_settings

settings = get_settings()


class FasterWhisperSTT:
    @cached_property
    def model(self):
        from faster_whisper import WhisperModel
        return WhisperModel(
            settings.stt_model,
            device=settings.stt_device,
            compute_type=settings.stt_compute_type,
        )

    async def transcribe(self, audio_path: str, language: str | None = None) -> str:
        def _run():
            segments, _info = self.model.transcribe(
                audio_path,
                language=settings.stt_language or None,
                beam_size=5,
                best_of=5,
                temperature=0.0,
                condition_on_previous_text=False,
                vad_filter=False,
                no_speech_threshold=0.6,
                log_prob_threshold=-1.0,
                compression_ratio_threshold=2.4,
            )
            return ' '.join(seg.text.strip() for seg in segments).strip()

        return await asyncio.to_thread(_run)


_stt = None


def get_stt():
    global _stt
    if _stt is None:
        _stt = FasterWhisperSTT()
    return _stt
