from app.core.config import get_settings
from app.services.llm.ollama import OllamaProvider

settings = get_settings()


def get_llm_provider():
    if settings.llm_provider == 'ollama':
        return OllamaProvider()
    raise ValueError(f'Unsupported LLM_PROVIDER={settings.llm_provider}')
