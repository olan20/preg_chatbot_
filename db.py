# db.py
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict

DB_PATH = "pregchat.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        lmp TEXT NOT NULL,
        edd TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()

def save_user(name: str, age: Optional[int], lmp_iso: str, edd_iso: str) -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.utcnow().isoformat()
    c.execute("""
    INSERT INTO users (name, age, lmp, edd, created_at)
    VALUES (?, ?, ?, ?, ?)
    """, (name, age, lmp_iso, edd_iso, now))
    conn.commit()
    rowid = c.lastrowid
    conn.close()
    return rowid

def get_user(user_id: int) -> Optional[Dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, age, lmp, edd, created_at FROM users WHERE id = ?", (user_id,))
    r = c.fetchone()
    conn.close()
    if not r:
        return None
    return {"id": r[0], "name": r[1], "age": r[2], "lmp": r[3], "edd": r[4], "created_at": r[5]}

def list_users() -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, age, lmp, edd, created_at FROM users ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "age": r[2], "lmp": r[3], "edd": r[4], "created_at": r[5]} for r in rows]


def get_events(limit: int = 100, path: str = DB_PATH):
    with closing(get_connection(path)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM events ORDER BY timestamp DESC LIMIT ?", (limit,))
        return [dict(r) for r in cur.fetchall()]