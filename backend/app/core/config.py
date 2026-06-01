from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    app_name: str = 'AI Voice Tutor'
    app_env: str = 'local'
    secret_key: str = 'change-me-please'
    access_token_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = 'http://localhost:8080,http://localhost:5173'

    database_url: str = 'postgresql+psycopg2://ai_voice:ai_voice_password@postgres:5432/ai_voice'

    vad_provider: str = 'energy'
    vad_threshold: float = 0.018
    vad_silence_ms: int = 2500
    vad_min_speech_ms: int = 300
    partial_transcript_interval_ms: int = 1500
    max_utterance_seconds: int = 20
    sample_rate: int = 16000

    stt_provider: str = 'faster_whisper'
    stt_model: str = 'small'
    stt_device: str = 'cpu'
    stt_compute_type: str = 'int8'

    llm_provider: str = 'ollama'
    llm_base_url: str = 'http://ollama:11434'
    llm_model: str = 'qwen2.5:3b'
    llm_temperature: float = 0.7
    llm_max_tokens: int = 512

    # Backend should normally call the lightweight HTTP gateway.
    # The gateway can use VieNeu today and another TTS provider later.
    tts_provider: str = 'gateway'
    tts_gateway_url: str = 'http://tts-gateway:9000'
    tts_timeout_seconds: int = 600
    tts_base_url: str = 'http://vieneu-tts:23333/v1'
    tts_model_id: str = 'pnnbao-ump/VieNeu-TTS-v2'
    tts_emotion: str = 'natural'
    tts_output_dir: str = '/app/static/tts'
    tts_public_prefix: str = '/static/tts'

    stt_language: str = "en"
    min_transcribe_seconds: float = 1.2
    @property
    def cors_origin_list(self) -> List[str]:
        return [x.strip() for x in self.cors_origins.split(',') if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
