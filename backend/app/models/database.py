from pathlib import Path

import aiosqlite

from app.config.settings import settings


async def init_db() -> None:
    Path(settings.DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id          TEXT PRIMARY KEY,
                filename     TEXT NOT NULL,
                file_size    INTEGER NOT NULL,
                upload_date TEXT NOT NULL,
                chunk_count INTEGER DEFAULT 0,
                status      TEXT DEFAULT 'processing',
                error_message TEXT,
                content_hash TEXT
            )
        """)

        columns = await db.execute_fetchall("PRAGMA table_info(documents)")
        existing = {column[1] for column in columns}
        for name in ("error_message", "content_hash"):
            if name not in existing:
                await db.execute(f"ALTER TABLE documents ADD COLUMN {name} TEXT")

        await db.execute("""
          CREATE TABLE IF NOT EXISTS conversations (
              id            TEXT PRIMARY KEY,
              title         TEXT NOT NULL DEFAULT 'New Chat',
              created_at    TEXT NOT NULL,
              updated_at    TEXT NOT NULL,
              doc_id        TEXT,
              summary_text  TEXT,
              FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE SET NULL
            )
        """)

        await db.execute("""
          CREATE TABLE IF NOT EXISTS messages (
              id                TEXT PRIMARY KEY,
              conversation_id   TEXT NOT NULL,
              role              TEXT NOT NULL,
              content           TEXT NOT NULL,
              sources_json      TEXT,
              created_at        TEXT NOT NULL,
              FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)

        await db.commit()
