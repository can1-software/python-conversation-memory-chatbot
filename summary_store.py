from sqlalchemy import text

def init_summary_table(engine):
    with engine.begin() as connection:
        connection.execute(text(
            """
                CREATE TABLE IF NOT EXISTS summaries (
                    session_id TEXT PRIMARY KEY,
                    summary TEXT NOT NULL,
                    summarized_count INTEGER NOT NULL
                )
            """
        ))

def get_summary(engine, session_id):
    with engine.connect() as connection:
        result = connection.execute(text(
            """
                SELECT summary, summarized_count
                FROM summaries
                WHERE session_id = :session_id
            """
        ), {"session_id": session_id}).fetchone()

        return (result[0], result[1]) if result else ("", 0)

def save_summary(engine, session_id, summary, count):
    with engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO summaries (session_id, summary, summarized_count)
            VALUES (:session_id, :summary, :count)
            ON CONFLICT(session_id) DO UPDATE SET
                summary = excluded.summary,
                summarized_count = excluded.summarized_count
        """), {
            "session_id": session_id,
            "summary": summary,
            "count": count
        })

        