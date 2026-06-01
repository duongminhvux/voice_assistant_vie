import httpx

from app.core.config import get_settings
from app.services.tts.base import TTSProvider

settings = get_settings()


class GatewayTTSProvider(TTSProvider):
    """Generic HTTP TTS gateway adapter.

    Backend stays lightweight and calls a separate TTS gateway. The gateway can
    use VieNeu today and can be swapped to F5/Fish/Edge later without changing
    this backend API.
    """

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or settings.tts_gateway_url).rstrip('/')

    async def list_voices(self) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.get(f'{self.base_url}/voices')
        except httpx.ConnectError as exc:
            raise RuntimeError(f'Cannot connect to TTS gateway at {self.base_url}') from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError('TTS gateway timeout while listing voices') from exc

        if resp.status_code >= 400:
            raise RuntimeError(f'TTS gateway /voices error {resp.status_code}: {resp.text[:1000]}')

        data = resp.json()
        return data.get('voices') or [{'id': 'default', 'name': 'Default'}]

    async def synthesize(self, text: str, voice: str = 'default', language: str = 'vi', style: str = 'natural') -> str:
        payload = {
            'text': text,
            'voice': voice,
            'language': language,
            'style': style,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.tts_timeout_seconds) as client:
                resp = await client.post(f'{self.base_url}/tts', json=payload)
        except httpx.ConnectError as exc:
            raise RuntimeError(f'Cannot connect to TTS gateway at {self.base_url}') from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError('TTS gateway timeout while synthesizing audio') from exc

        if resp.status_code >= 400:
            raise RuntimeError(f'TTS gateway /tts error {resp.status_code}: {resp.text[:1000]}')

        data = resp.json()
        audio_url = data.get('audio_url')
        if not audio_url:
            raise RuntimeError(f'TTS gateway returned no audio_url: {data}')
        return audio_url
