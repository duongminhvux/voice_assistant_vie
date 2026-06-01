import asyncio
import os
from functools import cached_property
from uuid import uuid4

from app.core.config import get_settings
from app.services.tts.base import TTSProvider

settings = get_settings()


class VieNeuProvider(TTSProvider):
    """VieNeu remote SDK adapter.

    The actual VieNeu model stays in its own Docker container.
    This backend only loads the lightweight remote SDK and calls the server at TTS_BASE_URL.
    """

    @cached_property
    def client(self):
        try:
            from vieneu import Vieneu
        except Exception as exc:
            raise RuntimeError(
                'VieNeu SDK is not installed in backend. Rebuild with INSTALL_VIENEU_SDK=true '
                'or set TTS_PROVIDER=mock for testing.'
            ) from exc

        return Vieneu(
            mode='remote',
            api_base=settings.tts_base_url,
            model_name=settings.tts_model_id,
            emotion=settings.tts_emotion,
        )

    async def list_voices(self) -> list[dict]:
        def _list():
            voices = self.client.list_preset_voices()
            return [{'name': desc, 'id': voice_id} for desc, voice_id in voices]

        try:
            return await asyncio.to_thread(_list)
        except Exception:
            return [{'id': 'default', 'name': 'Default VieNeu voice'}]

    async def synthesize(self, text: str, voice: str = 'default', language: str = 'vi', style: str = 'natural') -> str:
        os.makedirs(settings.tts_output_dir, exist_ok=True)
        filename = f'vieneu_{uuid4().hex}.wav'
        output_path = os.path.join(settings.tts_output_dir, filename)

        def _infer_and_save():
            kwargs = {'text': text}
            if voice and voice != 'default':
                kwargs['voice'] = self.client.get_preset_voice(voice)
            if style and style != settings.tts_emotion:
                # VieNeu supports emotion presets such as natural/storytelling depending on version.
                kwargs['emotion_tag'] = None if style == 'storytelling' else '<|emotion_0|>'
            audio = self.client.infer(**kwargs)
            self.client.save(audio, output_path)

        await asyncio.to_thread(_infer_and_save)
        return f'{settings.tts_public_prefix}/{filename}'
