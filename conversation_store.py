import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone


DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "db",
    "conversations.sqlite3",
)


def _connect(path):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            history TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    return connection


@contextmanager
def _connection(path):
    connection = _connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def _clean_history(history):
    if not isinstance(history, list):
        return []
    return [
        {"role": item["role"], "content": item["content"]}
        for item in history
        if isinstance(item, dict)
        and item.get("role") in {"user", "assistant"}
        and isinstance(item.get("content"), str)
        and item["content"].strip()
    ]


def save_conversation(history, conversation_id=None, path=DEFAULT_PATH):
    clean_history = _clean_history(history)
    first_question = next(
        (item["content"] for item in clean_history if item["role"] == "user"),
        "Nouvelle discussion",
    )
    title = re.sub(r"\s+", " ", first_question).strip()[:72]
    conversation_id = conversation_id or str(uuid.uuid4())
    updated_at = datetime.now(timezone.utc).isoformat()

    with _connection(path) as connection:
        connection.execute(
            """
            INSERT INTO conversations (id, title, history, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                history = excluded.history,
                updated_at = excluded.updated_at
            """,
            (
                conversation_id,
                title,
                json.dumps(clean_history, ensure_ascii=False),
                updated_at,
            ),
        )
    return conversation_id


def list_conversations(path=DEFAULT_PATH, limit=30):
    with _connection(path) as connection:
        rows = connection.execute(
            """
            SELECT id, title, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return rows


def load_conversation(conversation_id, path=DEFAULT_PATH):
    with _connection(path) as connection:
        row = connection.execute(
            "SELECT history FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    if row is None:
        raise KeyError("Discussion introuvable.")
    try:
        history = json.loads(row[0])
    except json.JSONDecodeError as exc:
        raise ValueError("L'historique de la discussion est invalide.") from exc
    return _clean_history(history)
