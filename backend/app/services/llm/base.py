from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> str:
        raise NotImplementedError

    async def list_models(self) -> list[str]:
        return []

    async def has_model(self, model: str) -> bool:
        return model in await self.list_models()

    async def pull_model(self, model: str) -> dict:
        raise NotImplementedError
