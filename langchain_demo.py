from chat_repository import ChatRepository  # Veritabanı sınıfını yükler.
from chat_service import ChatService  # Chatbot servisini yükler.

repository = ChatRepository()  # Veritabanı nesnesini oluşturur.

service = ChatService(repository)  # Repository nesnesini servise gönderir.


def stream_chat(session_id: str, question: str):
    yield from service.stream_chat(
        session_id, question
    )  # Streaming işlemini servise yönlendirir.


def main():
    while True:  # Sohbet seçme döngüsü.
        session_id = input("Sohbet ID: ").strip()  # Sohbet kimliğini alır.

        if session_id.lower() == "exit":
            break  # Programı kapatır.

        if not session_id:
            continue  # Boş sohbet kimliğini engeller.

        while True:  # Mesajlaşma döngüsü.
            question = input("Siz: ").strip()  # Kullanıcı mesajını alır.

            if question.lower() == "exit":
                return  # Programı tamamen kapatır.

            if question.lower() == "back":
                break  # Sohbet seçimine döner.

            if not question:
                continue  # Boş mesajı engeller.

            print("AI: ", end="", flush=True)  # AI başlığını gösterir.

            for chunk in stream_chat(session_id, question):
                print(chunk, end="", flush=True)  # Gelen parçayı gösterir.

            print()  # Alt satıra geçer.


if __name__ == "__main__":
    main()  # Dosya doğrudan çalıştırıldığında programı başlatır.