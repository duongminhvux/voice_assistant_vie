from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    username: str

    class Config:
        from_attributes = True


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    mode: str = 'english_tutor'
    model: str | None = None
    conversation_id: int | None = None
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int
    audio_url: str | None = None


class TTSRequest(BaseModel):
    text: str
    voice: str = 'default'
    language: str = 'vi'
    style: str = 'natural'


class TTSResponse(BaseModel):
    audio_url: str
    provider: str


class PullModelRequest(BaseModel):
    model: str
