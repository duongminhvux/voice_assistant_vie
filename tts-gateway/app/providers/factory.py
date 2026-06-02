# Sửa lại ở đầu file tts-gateway/app/providers/factory.py
from providers.mock import MockTTSProvider
from providers.vieneu_remote import VieNeuRemoteProvider
from settings import settings

_provider = None


def get_provider():
    global _provider    
    if _provider is not None:
        return _provider

    if settings.provider in {'vieneu', 'vieneu_remote'}:
        _provider = VieNeuRemoteProvider()
    elif settings.provider == 'mock':
        _provider = MockTTSProvider()
    else:
        raise ValueError(f'Unsupported GATEWAY_TTS_PROVIDER={settings.provider}')
    return _provider
