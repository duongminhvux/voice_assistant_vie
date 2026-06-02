import time
from dataclasses import dataclass, field
from app.core.config import get_settings
from app.services.stt.faster_whisper_service import get_stt
from app.services.vad import VADService
from app.utils.audio import write_pcm16_wav

settings = get_settings()

@dataclass
class VoiceSession:
    vad: VADService = field(default_factory=VADService)
    in_speech: bool = False
    speech_started_at: float | None = None
    last_voice_at: float | None = None
    last_partial_at: float = 0.0
    utterance_pcm: bytearray = field(default_factory=bytearray)
    pre_buffer: bytearray = field(default_factory=bytearray)
    last_sent_text: str = "" # Lưu vết văn bản đã emit gần nhất để tránh overload websocket

    async def feed(self, pcm_bytes: bytes) -> list[dict]:
        now = time.monotonic()
        events: list[dict] = []
        speech = self.vad.is_speech(pcm_bytes)

        # Lưu pre-buffer tránh mất âm đầu câu
        max_pre_bytes = int(settings.sample_rate * 2 * 0.35)
        self.pre_buffer.extend(pcm_bytes)
        if len(self.pre_buffer) > max_pre_bytes:
            del self.pre_buffer[:-max_pre_bytes]

        if speech:
            if not self.in_speech:
                self.in_speech = True
                self.speech_started_at = now
                self.utterance_pcm = bytearray(self.pre_buffer)
                events.append({'type': 'speech_start'})
            self.last_voice_at = now
            self.utterance_pcm.extend(pcm_bytes)
        elif self.in_speech:
            self.utterance_pcm.extend(pcm_bytes)

        if self.in_speech and self.speech_started_at:
            duration_ms = (now - self.speech_started_at) * 1000
            silence_ms = (now - (self.last_voice_at or now)) * 1000

            # Gửi text REALTIME liên tục dựa trên interval nhỏ (200ms)
            if now - self.last_partial_at >= settings.partial_transcript_interval_ms / 1000:
                self.last_partial_at = now
                if duration_ms >= settings.vad_min_speech_ms:
                    partial_text = await self._transcribe(bytes(self.utterance_pcm), prefix='partial')
                    
                    # Chỉ gửi event lên Frontend nếu có chữ mới xuất hiện
                    if partial_text and partial_text != self.last_sent_text:
                        events.append({'type': 'partial_transcript', 'text': partial_text})
                        self.last_sent_text = partial_text

            # Kiểm tra chốt câu khi dừng nói
            should_end = silence_ms >= settings.vad_silence_ms
            too_long = duration_ms >= settings.max_utterance_seconds * 1000
            
            if should_end or too_long:
                final_pcm = bytes(self.utterance_pcm)
                self._reset()
                text = await self._transcribe(final_pcm, prefix='final')
                if text:
                    events.append({'type': 'speech_end', 'text': text})
                else:
                    events.append({'type': 'speech_cancelled', 'reason': 'empty_transcript'})

        return events

    async def _transcribe(self, pcm_bytes: bytes, prefix: str) -> str:
        if len(pcm_bytes) < settings.sample_rate * 2 * 0.25:
            return ''
        path = write_pcm16_wav(pcm_bytes, sample_rate=settings.sample_rate, prefix=prefix)
        return await get_stt().transcribe(path)

    def _reset(self):
        self.in_speech = False
        self.speech_started_at = None
        self.last_voice_at = None
        self.last_partial_at = 0.0
        self.utterance_pcm = bytearray()
        self.pre_buffer = bytearray()
        self.last_sent_text = ""