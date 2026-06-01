import os

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from gateway.providers.factory import get_provider
from gateway.settings import settings

app = FastAPI(title='AI Voice Tutor TTS Gateway')
os.makedirs('/app/static', exist_ok=True)
os.makedirs(settings.output_dir, exist_ok=True)
app.mount('/static', StaticFiles(directory='/app/static'), name='static')


class TTSRequest(BaseModel):
    text: str
    voice: str = 'default'
    language: str = 'vi'
    style: str = 'natural'


@app.get('/health')
def health():
    return {
        'ok': True,
        'provider': settings.provider,
        'vieneu_api_base': settings.vieneu_api_base,
        'vieneu_model_id': settings.vieneu_model_id,
    }


@app.get('/voices')
async def voices():
    try:
        return {'voices': await get_provider().list_voices()}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post('/tts')
async def tts(payload: TTSRequest):
    try:
        audio_url = await get_provider().synthesize(
            text=payload.text,
            voice=payload.voice,
            language=payload.language,
            style=payload.style,
        )
        return {'audio_url': audio_url, 'provider': settings.provider}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
