import asyncio
import os
from functools import cached_property
from uuid import uuid4

from gateway.providers.base import TTSProvider
from gateway.settings import settings


class VieNeuRemoteProvider(TTSProvider):
    """VieNeu SDK remote adapter.

    The model server remains in the separate `vieneu-tts` container and exposes
    an LMDeploy/OpenAI-compatible API at /v1. That API returns speech tokens, not
    a wav file. The VieNeu SDK in this gateway performs the token decoding and
    saves a wav file into the shared static volume.
    """

    @cached_property
    def client(self):
        try:
            from vieneu import Vieneu
        except Exception as exc:
            raise RuntimeError(
                'VieNeu SDK is not available inside tts-gateway. Build the gateway from '
                'pnnbao/vieneu-tts:latest or set GATEWAY_TTS_PROVIDER=mock.'
            ) from exc

        try:
            return Vieneu(
                mode='remote',
                api_base=settings.vieneu_api_base,
                model_name=settings.vieneu_model_id,
                emotion=settings.vieneu_emotion,
            )
        except TypeError:
            # Some SDK versions may not accept `emotion` in __init__.
            return Vieneu(
                mode='remote',
                api_base=settings.vieneu_api_base,
                model_name=settings.vieneu_model_id,
            )

    async def list_voices(self) -> list[dict]:
        def _list():
            try:
                voices = self.client.list_preset_voices()
                return [{'name': str(desc), 'id': str(voice_id)} for desc, voice_id in voices]
            except Exception:
                return [{'id': 'default', 'name': 'Default VieNeu voice'}]

        return await asyncio.to_thread(_list)

    async def synthesize(self, text: str, voice: str = 'default', language: str = 'vi', style: str = 'natural') -> str:
        clean_text = (text or '').strip()
        if not clean_text:
            raise ValueError('Text is required')

        os.makedirs(settings.output_dir, exist_ok=True)
        filename = f'vieneu_{uuid4().hex}.wav'
        output_path = os.path.join(settings.output_dir, filename)

        def _infer_and_save():
            kwargs = {'text': clean_text}
            if voice and voice != 'default':
                kwargs['voice'] = self.client.get_preset_voice(voice)

            # Try the richer style/emotion call first. If the installed SDK does
            # not support the extra kwarg, retry with the minimal stable call.
            if style and style not in {'natural', settings.vieneu_emotion}:
                kwargs_with_style = dict(kwargs)
                # Current VieNeu examples use emotion tags/presets differently
                # across versions, so keep this conservative.
                if style == 'storytelling':
                    kwargs_with_style['emotion_tag'] = None
                try:
                    audio = self.client.infer(**kwargs_with_style)
                except TypeError:
                    audio = self.client.infer(**kwargs)
            else:
                audio = self.client.infer(**kwargs)

            self.client.save(audio, output_path)

        await asyncio.to_thread(_infer_and_save)
        return f'{settings.public_prefix}/{filename}'
