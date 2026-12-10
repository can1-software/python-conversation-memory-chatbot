from dotenv import load_dotenv  # Ortam değişkenlerini yükler.
from langchain_groq import ChatGroq  # Groq modeline erişir.
from langchain_core.messages import HumanMessage, AIMessage  # Mesaj sınıflarını yükler.
from summary_service import summarize  # Özetleme fonksiyonunu yükler.

load_dotenv()  # .env dosyasını okur.

llm = ChatGroq(  # Chat modelini oluşturur.
    model="openai/gpt-oss-20b",  # Kullanılacak model.
    temperature=0.2,  # Rastlantısallığı azaltır.
    max_tokens=1000  # Çıktı token sınırı.
)

messages = [  # Özetlenecek örnek konuşma.
    HumanMessage(content="Benim adım John."),
    AIMessage(content="Merhaba John!"),
    HumanMessage(content="New York'ta yaşıyorum."),
    AIMessage(content="New York güzel bir şehir."),
    HumanMessage(content="Python ile yapay zekâ geliştiriyorum."),
    AIMessage(content="Python yapay zekâ için uygun bir dildir.")
]

summary = summarize(llm, messages)  # Konuşmayı özetler.

print(summary)  # Oluşturulan özeti gösterir.