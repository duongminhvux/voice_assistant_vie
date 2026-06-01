import os


class Settings:
    provider: str = os.getenv('GATEWAY_TTS_PROVIDER', 'vieneu_remote')

    vieneu_api_base: str = os.getenv('VIENEU_API_BASE', 'http://vieneu-tts:23333/v1')
    vieneu_model_id: str = os.getenv('VIENEU_MODEL_ID', 'pnnbao-ump/VieNeu-TTS-v2')
    vieneu_emotion: str = os.getenv('VIENEU_EMOTION', 'natural')

    output_dir: str = os.getenv('TTS_OUTPUT_DIR', '/app/static/tts')
    public_prefix: str = os.getenv('TTS_PUBLIC_PREFIX', '/static/tts')


settings = Settings()
