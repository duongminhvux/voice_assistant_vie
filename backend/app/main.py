from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.database import Base, engine
from app.routers import auth, chat, voice

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.mount('/static', StaticFiles(directory='/app/static'), name='static')


@app.on_event('startup')
def startup():
    Base.metadata.create_all(bind=engine)


@app.get('/api/health')
def health():
    return {'ok': True, 'app': settings.app_name}


app.include_router(auth.router, prefix='/api')
app.include_router(chat.router, prefix='/api')
app.include_router(voice.router, prefix='/ws')
