from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user
from app.database import get_db
from app.models import Conversation, Message, User
from app.schemas import ChatRequest, ChatResponse, PullModelRequest
from app.services.llm.factory import get_llm_provider
from app.services.prompts import build_messages
from app.services.tts.factory import get_tts_provider

router = APIRouter(tags=['chat'])
settings = get_settings()


@router.post('/chat', response_model=ChatResponse)
async def chat(payload: ChatRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = None
    if payload.conversation_id:
        conversation = db.get(Conversation, payload.conversation_id)
        if not conversation or conversation.user_id != user.id:
            raise HTTPException(status_code=404, detail='Conversation not found')
    if not conversation:
        conversation = Conversation(user_id=user.id, title=payload.message[:80] or 'New conversation')
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    history = [{'role': item.role, 'content': item.content} for item in payload.history]
    messages = build_messages(payload.mode, history, payload.message)
    try:
        reply = await get_llm_provider().chat(
            messages,
            model=payload.model or settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f'LLM/Ollama error: {exc}') from exc

    db.add(Message(conversation_id=conversation.id, role='user', content=payload.message, input_type='text'))
    db.add(Message(conversation_id=conversation.id, role='assistant', content=reply, input_type='text'))
    conversation.updated_at = datetime.utcnow()
    db.commit()
    return ChatResponse(reply=reply, conversation_id=conversation.id)


@router.get('/models')
async def list_models(user: User = Depends(get_current_user)):
    return {'models': await get_llm_provider().list_models()}


@router.post('/models/pull')
async def pull_model(payload: PullModelRequest, user: User = Depends(get_current_user)):
    if not payload.model or len(payload.model) > 120:
        raise HTTPException(status_code=400, detail='Invalid model name')
    try:
        result = await get_llm_provider().pull_model(payload.model)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f'Ollama pull error: {exc}') from exc
    return {'ok': True, 'result': result, 'already_exists': bool(result.get('already_exists'))}


@router.get('/tts/voices')
async def list_voices(user: User = Depends(get_current_user)):
    return {'voices': await get_tts_provider().list_voices()}


@router.post('/tts')
async def synthesize(payload: dict, user: User = Depends(get_current_user)):
    text = payload.get('text', '')
    if not text.strip():
        raise HTTPException(status_code=400, detail='Text is required')
    audio_url = await get_tts_provider().synthesize(
        text=text,
        voice=payload.get('voice', 'default'),
        language=payload.get('language', 'vi'),
        style=payload.get('style', 'natural'),
    )
    return {'audio_url': audio_url}
