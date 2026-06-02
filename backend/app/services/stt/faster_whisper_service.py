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
            device=settings.stt_device,        # Sẽ nhận "cuda" từ .env
            compute_type=settings.stt_compute_type,  # Sẽ nhận "float16" từ .env
        )

    async def transcribe(self, audio_path: str, language: str | None = None) -> str:
        def _run():
            # Tối ưu hóa tối đa tốc độ cho GPU và streaming
            segments, _info = self.model.transcribe(
                audio_path,
                language=settings.stt_language if settings.stt_language in ["vi", "en"] else "vi",
                beam_size=1,                           # beam_size=1 giúp GPU phản hồi ngay lập tức
                temperature=0.0,
                condition_on_previous_text=False,
                vad_filter=True,                       # Bật VAD nội bộ của Whisper để loại bỏ nhiễu nhanh
            )
            return ' '.join(seg.text.strip() for seg in segments).strip()

        return await asyncio.to_thread(_run)

_stt = None

def get_stt():
    global _stt
    if _stt is None:
        _stt = FasterWhisperSTT()
    return _stt