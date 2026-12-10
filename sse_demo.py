import json  # Python verilerini JSON formatına dönüştürür.
import logging  # Teknik hataları kaydeder.
from fastapi import FastAPI, HTTPException, Request  # API ve hata yönetimi.
from fastapi.exceptions import RequestValidationError  # Doğrulama hatalarını yakalar.
from fastapi.responses import StreamingResponse, JSONResponse  # HTTP cevaplarını oluşturur.
from pydantic import BaseModel  # Gelen verileri doğrular.
from langchain_demo import stream_chat  # Streaming fonksiyonunu yükler.

app = FastAPI(title="SSE Chatbot Demo")  # FastAPI uygulamasını oluşturur.

logger = logging.getLogger(__name__)  # Logger oluşturur.


class ChatRequest(BaseModel):  # İstek veri yapısını tanımlar.
    session_id: str  # Sohbet kimliği.
    message: str  # Kullanıcı mesajı.


@app.exception_handler(RequestValidationError)  # Doğrulama hatalarını yakalar.
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Geçerli bir sohbet kimliği ve mesaj gönderiniz."}
    )


def create_event(event_type: str, data: dict):  # SSE mesajını oluşturur.
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def generate_events(session_id: str, message: str):  # SSE parçalarını üretir.
    try:
        for chunk in stream_chat(session_id, message):  # LLM parçalarını alır.
            if chunk:  # Boş parçaları kontrol eder.
                yield create_event("chunk", {"content": chunk})  # Metin parçasını gönderir.

        yield create_event("done", {})  # Cevabın tamamlandığını bildirir.

    except Exception:
        logger.exception("Chat streaming failed")  # Teknik hatayı kaydeder.
        yield create_event("error", {"message": "Cevap üretilirken hata oluştu."})


@app.post("/chat/stream")  # Streaming endpoint'ini oluşturur.
def chat(request: ChatRequest):
    session_id = request.session_id.strip()  # Sohbet kimliğini temizler.
    message = request.message.strip()  # Mesajı temizler.

    if not session_id or not message:  # Boş alanları kontrol eder.
        raise HTTPException(
            status_code=422,
            detail="Sohbet kimliği ve mesaj boş olamaz."
        )

    return StreamingResponse(  # Verileri parça parça gönderir.
        generate_events(session_id, message),  # Veri üreten fonksiyon.
        media_type="text/event-stream",  # SSE içerik türü.
        headers={"Cache-Control": "no-cache"}  # Önbelleğe alınmasını engeller.
    )