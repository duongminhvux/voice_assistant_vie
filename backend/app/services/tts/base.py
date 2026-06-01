from abc import ABC, abstractmethod


class TTSProvider(ABC):
    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: str = 'default',
        language: str = 'vi',
        style: str = 'natural',
    ) -> str:
        """Return public audio URL."""
        raise NotImplementedError

    async def list_voices(self) -> list[dict]:
        return [{'id': 'default', 'name': 'Default'}]
