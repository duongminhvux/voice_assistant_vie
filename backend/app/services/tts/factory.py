from app.core.config import get_settings
from app.services.tts.gateway import GatewayTTSProvider
from app.services.tts.mock import MockTTSProvider

settings = get_settings()
_provider = None


def get_tts_provider():
    global _provider
    if _provider is not None:
        return _provider

    # Keep backward compatibility: old .env files may still say TTS_PROVIDER=vieneu.
    # We now route VieNeu through the generic gateway so ai-backend does not need
    # the heavy VieNeu SDK.
    if settings.tts_provider in {'gateway', 'vieneu_gateway', 'vieneu'}:
        _provider = GatewayTTSProvider()
    elif settings.tts_provider == 'mock':
        _provider = MockTTSProvider()
    else:
        raise ValueError(f'Unsupported TTS_PROVIDER={settings.tts_provider}')
    return _provider
