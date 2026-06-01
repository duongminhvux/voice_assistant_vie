import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMProvider

settings = get_settings()


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or settings.llm_base_url).rstrip('/')

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> str:
        selected_model = model or settings.llm_model
        payload = {
            'model': selected_model,
            'messages': messages,
            'stream': False,
            'options': {
                'temperature': temperature,
                'num_predict': max_tokens,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=180) as client:
                resp = await client.post(f'{self.base_url}/api/chat', json=payload)
        except httpx.ConnectError as exc:
            raise RuntimeError(
                f'Cannot connect to Ollama at {self.base_url}. Check LLM_BASE_URL and Docker network.'
            ) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError(f'Ollama timeout while using model {selected_model}.') from exc

        if resp.status_code >= 400:
            raise RuntimeError(f'Ollama returned {resp.status_code}: {resp.text[:1000]}')

        data = resp.json()
        content = data.get('message', {}).get('content', '').strip()
        if not content:
            raise RuntimeError(f'Ollama returned empty response: {data}')
        return content

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(f'{self.base_url}/api/tags')
        except httpx.ConnectError as exc:
            raise RuntimeError(f'Cannot connect to Ollama at {self.base_url}.') from exc

        if resp.status_code >= 400:
            raise RuntimeError(f'Ollama /api/tags error {resp.status_code}: {resp.text[:1000]}')

        data = resp.json()
        return [m.get('name', '') for m in data.get('models', []) if m.get('name')]

    async def has_model(self, model: str) -> bool:
        return model in await self.list_models()

    async def pull_model(self, model: str) -> dict:
        model = model.strip()
        if await self.has_model(model):
            return {'status': 'already_exists', 'model': model, 'already_exists': True}

        payload = {'model': model, 'stream': False}
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                resp = await client.post(f'{self.base_url}/api/pull', json=payload)
        except httpx.ConnectError as exc:
            raise RuntimeError(f'Cannot connect to Ollama at {self.base_url}.') from exc

        if resp.status_code >= 400:
            raise RuntimeError(f'Ollama pull error {resp.status_code}: {resp.text[:1000]}')

        return {'status': 'pulled', 'model': model, 'already_exists': False, 'ollama': resp.json()}
