import os  # Ortam değişkenlerini okur.
import re  # Metin biçimini doğrular.
import json  # JSON dönüşümlerini yapar.
import secrets  # Güvenli rastgele kimlik üretir.
import hashlib  # Ziyaretçi kimliğini hash eder.
import logging  # Teknik hataları kaydeder.
from pathlib import Path  # Dosya yollarını yönetir.
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from chat_repository import ChatRepository
from chat_service import ChatService
from rate_limiter import RateLimiter  # Rate limiting sınıfını yükler.

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Conversation Memory Chatbot")

logger = logging.getLogger(__name__)

repository = ChatRepository()
service = ChatService(repository)

rate_limiter = RateLimiter()  # Rate limiter nesnesini oluşturur.

MAX_MESSAGE_LENGTH = 4000  # Maksimum mesaj uzunluğunu belirler.

COOKIE_NAME = "visitor_token"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


@app.middleware("http")
async def visitor_middleware(request: Request, call_next):

    token = request.cookies.get(COOKIE_NAME)  # Ziyaretçi cookie'sini okur.

    is_new = not token or not re.fullmatch(
        r"[A-Za-z0-9_-]{43}", token
    )  # Cookie biçimini kontrol eder.

    if is_new:
        token = secrets.token_urlsafe(32)  # Yeni ziyaretçi kimliği oluşturur.

    request.state.owner_id = hashlib.sha256(
        token.encode()
    ).hexdigest()  # Ziyaretçi kimliğini hash eder.

    response = await call_next(request)  # İsteği endpoint'e gönderir.

    if is_new:
        response.set_cookie(
            key=COOKIE_NAME,
            value=token,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="strict",
            max_age=COOKIE_MAX_AGE,
            path="/"
        )

    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"

    return response


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Geçerli bir istek gönderiniz."}
    )


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static/index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/sessions", status_code=201)
def create_session(request: Request):
    return repository.create_session(
        request.state.owner_id
    )  # Ziyaretçiye özel sohbet oluşturur.


@app.get("/sessions")
def get_sessions(request: Request):
    return repository.get_sessions(
        request.state.owner_id
    )  # Ziyaretçinin sohbetlerini getirir.


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str, request: Request):

    if not repository.session_exists(
        session_id,
        request.state.owner_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Sohbet bulunamadı."
        )

    messages = repository.get_messages(session_id)

    return [
        {
            "role": "user" if message.type == "human" else "assistant",
            "content": message.content
        }
        for message in messages
    ]


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str, request: Request):

    if not repository.delete_session(
        session_id,
        request.state.owner_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Sohbet bulunamadı."
        )

    return {"message": "Sohbet başarıyla silindi."}


def create_event(event_type: str, data: dict):
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def generate_events(session_id: str, message: str):

    try:
        for chunk in service.stream_chat(session_id, message):
            if chunk:
                yield create_event("chunk", {"content": chunk})

        yield create_event("done", {})

    except Exception:

        logger.exception("Chat streaming failed")

        yield create_event("error", {
            "message": "Cevap üretilirken hata oluştu."
        })


@app.post("/chat/stream")
def chat(data: ChatRequest, request: Request):

    session_id = data.session_id.strip()
    message = data.message.strip()

    if not session_id or not message:
        raise HTTPException(
            status_code=422,
            detail="Sohbet kimliği ve mesaj boş olamaz."
        )

    if len(message) > MAX_MESSAGE_LENGTH:
        raise HTTPException(
            status_code=422,
            detail="Mesaj en fazla 4000 karakter olabilir."
        )  # Çok uzun mesajları engeller.

    if not repository.session_exists(
        session_id,
        request.state.owner_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Sohbet bulunamadı."
        )

    retry_after = rate_limiter.check(
        request.state.owner_id
    )  # Ziyaretçinin kullanım limitini kontrol eder.

    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail=f"Kullanım limitine ulaşıldı. {retry_after} saniye sonra tekrar deneyiniz.",
            headers={
                "Retry-After": str(retry_after)
            }
        )  # Limit aşıldığında LLM isteğini engeller.

    return StreamingResponse(
        generate_events(session_id, message),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"}
    )