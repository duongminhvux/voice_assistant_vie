from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_user_from_token
from app.database import SessionLocal
from app.models import Conversation, Message
from app.services.llm.factory import get_llm_provider
from app.services.prompts import build_messages
from app.services.tts.factory import get_tts_provider
from app.services.voice_session import VoiceSession

router = APIRouter(tags=['voice'])
settings = get_settings()


@router.websocket('/voice')
async def voice_ws(websocket: WebSocket):
    token = websocket.query_params.get('token', '')
    model = websocket.query_params.get('model') or settings.llm_model
    mode = websocket.query_params.get('mode') or 'english_tutor'
    voice = websocket.query_params.get('voice') or 'default'
    conversation_id_raw = websocket.query_params.get('conversation_id')

    db: Session = SessionLocal()
    user = get_user_from_token(token, db)
    if not user:
        await websocket.close(code=4401)
        db.close()
        return

    await websocket.accept()
    await websocket.send_json({'type': 'ready', 'sample_rate': settings.sample_rate})

    session = VoiceSession()
    conversation = None
    if conversation_id_raw:
        try:
            conversation = db.get(Conversation, int(conversation_id_raw))
        except Exception:
            conversation = None
    if not conversation or conversation.user_id != user.id:
        conversation = Conversation(user_id=user.id, title='Voice conversation')
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    try:
        while True:
            try:
                pcm_bytes = await websocket.receive_bytes()
            except WebSocketDisconnect:
                break
            except RuntimeError:
                # Starlette raises this when receive() is called after disconnect.
                # This can happen if the browser AudioWorklet crashes/closes the socket.
                break

            if not pcm_bytes:
                continue

            events = await session.feed(pcm_bytes)
            for event in events:
                await websocket.send_json(event)

                if event.get('type') != 'speech_end':
                    continue

                user_text = event.get('text', '').strip()
                if not user_text:
                    continue

                db.add(Message(conversation_id=conversation.id, role='user', content=user_text, input_type='voice'))
                db.commit()

                history_rows = (
                    db.query(Message)
                    .filter(Message.conversation_id == conversation.id)
                    .order_by(Message.id.desc())
                    .limit(12)
                    .all()
                )
                history = [
                    {'role': m.role, 'content': m.content}
                    for m in reversed(history_rows)
                    if m.role in {'user', 'assistant'}
                ]
                messages = build_messages(mode, history, user_text)

                try:
                    reply = await get_llm_provider().chat(
                        messages,
                        model=model,
                        temperature=settings.llm_temperature,
                        max_tokens=settings.llm_max_tokens,
                    )
                except Exception as exc:
                    await websocket.send_json({'type': 'llm_error', 'message': str(exc)})
                    continue

                await websocket.send_json({'type': 'assistant_reply', 'text': reply})

                audio_url = None
                try:
                    audio_url = await get_tts_provider().synthesize(reply, voice=voice, language='vi')
                    await websocket.send_json({'type': 'tts_audio', 'audio_url': audio_url})
                except Exception as exc:
                    await websocket.send_json({'type': 'tts_error', 'message': str(exc)})

                db.add(Message(conversation_id=conversation.id, role='assistant', content=reply, input_type='voice', audio_url=audio_url))
                conversation.updated_at = datetime.utcnow()
                db.commit()
    finally:
        db.close()
