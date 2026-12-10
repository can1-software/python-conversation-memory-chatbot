import json  # JSON dönüşümlerini yapar.
from uuid import uuid4  # Benzersiz kimlik üretir.
from pathlib import Path  # Dosya yollarını yönetir.
from sqlalchemy import create_engine, text  # Veritabanı işlemlerini sağlar.
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    message_to_dict,
    messages_from_dict
)
from summary_store import (
    init_summary_table,
    get_summary,
    save_summary
)


class ChatRepository:

    def __init__(self):
        db_path = Path(__file__).resolve().parent / "chat_history.db"

        self.engine = create_engine(
            f"sqlite:///{db_path.as_posix()}"
        )  # SQLite bağlantısını oluşturur.

        self.init_table()
        init_summary_table(self.engine)

    def init_table(self):
        with self.engine.begin() as connection:

            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    owner_id TEXT
                )
            """))  # Sohbet tablosunu oluşturur.

            columns = connection.execute(
                text("PRAGMA table_info(sessions)")
            ).fetchall()  # Mevcut sütunları getirir.

            if not any(column[1] == "owner_id" for column in columns):
                connection.execute(text("""
                    ALTER TABLE sessions
                    ADD COLUMN owner_id TEXT
                """))  # Eski tabloya yeni sütunu ekler.

            connection.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_sessions_owner
                ON sessions (owner_id)
            """))  # Ziyaretçiye göre aramayı hızlandırır.

            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    message TEXT NOT NULL
                )
            """))

            connection.execute(text("""
                INSERT OR IGNORE INTO sessions (id, title)
                SELECT DISTINCT session_id, session_id
                FROM messages
            """))  # Eski terminal sohbetlerini korur.

    def create_session(self, owner_id: str):
        session_id = str(uuid4())  # Sohbet kimliğini oluşturur.

        with self.engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO sessions (id, title, owner_id)
                VALUES (:id, :title, :owner_id)
            """), {
                "id": session_id,
                "title": "Yeni sohbet",
                "owner_id": owner_id
            })  # Sohbeti ziyaretçiyle ilişkilendirir.

        return {
            "id": session_id,
            "title": "Yeni sohbet"
        }

    def get_sessions(self, owner_id: str):
        with self.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT id, title
                FROM sessions
                WHERE owner_id = :owner_id
                ORDER BY rowid DESC
            """), {
                "owner_id": owner_id
            }).mappings().all()  # Sadece ziyaretçinin sohbetlerini getirir.

        return [dict(row) for row in rows]

    def session_exists(self, session_id: str, owner_id: str):
        with self.engine.connect() as connection:
            result = connection.execute(text("""
                SELECT id
                FROM sessions
                WHERE id = :id
                AND owner_id = :owner_id
            """), {
                "id": session_id,
                "owner_id": owner_id
            }).fetchone()  # Sohbet sahipliğini kontrol eder.

        return result is not None

    def get_messages(self, session_id: str):
        with self.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT message
                FROM messages
                WHERE session_id = :session_id
                ORDER BY id ASC
            """), {
                "session_id": session_id
            }).fetchall()  # Sohbet mesajlarını getirir.

        data = [json.loads(row[0]) for row in rows]

        return messages_from_dict(data)  # LangChain mesajlarına dönüştürür.

    def save_exchange(self, session_id: str, question: str, answer: str):
        messages = [
            HumanMessage(content=question),
            AIMessage(content=answer)
        ]

        with self.engine.begin() as connection:

            connection.execute(text("""
                INSERT OR IGNORE INTO sessions (id, title)
                VALUES (:id, :title)
            """), {
                "id": session_id,
                "title": question[:50]
            })  # Terminal sohbetlerini destekler.

            connection.execute(text("""
                UPDATE sessions
                SET title = :title
                WHERE id = :id
                AND title = 'Yeni sohbet'
            """), {
                "id": session_id,
                "title": question[:50]
            })  # Sohbet başlığını günceller.

            for message in messages:
                connection.execute(text("""
                    INSERT INTO messages (session_id, message)
                    VALUES (:session_id, :message)
                """), {
                    "session_id": session_id,
                    "message": json.dumps(
                        message_to_dict(message),
                        ensure_ascii=False
                    )
                })  # Mesajları SQLite'a kaydeder.

    def get_summary(self, session_id: str):
        return get_summary(self.engine, session_id)

    def save_summary(self, session_id: str, summary: str, count: int):
        save_summary(self.engine, session_id, summary, count)

    def clear_summary(self, session_id: str):
        with self.engine.begin() as connection:
            connection.execute(text("""
                DELETE FROM summaries
                WHERE session_id = :session_id
            """), {
                "session_id": session_id
            })

    def delete_session(self, session_id: str, owner_id: str):
        with self.engine.begin() as connection:

            result = connection.execute(text("""
                DELETE FROM sessions
                WHERE id = :session_id
                AND owner_id = :owner_id
            """), {
                "session_id": session_id,
                "owner_id": owner_id
            })  # Yalnızca sohbet sahibi silebilir.

            if result.rowcount == 0:
                return False  # Sohbet bulunamadı veya ziyaretçiye ait değil.

            connection.execute(text("""
                DELETE FROM messages
                WHERE session_id = :session_id
            """), {"session_id": session_id})

            connection.execute(text("""
                DELETE FROM summaries
                WHERE session_id = :session_id
            """), {"session_id": session_id})

            return True