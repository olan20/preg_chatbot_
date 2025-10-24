# db.py
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Tuple

DB_PATH = "pregchat.db"

# === Initialize Database ===
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # --- Users table ---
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
    
    # --- ANC Reminders table ---
    c.execute("""
    CREATE TABLE IF NOT EXISTS anc_reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        visit_number INTEGER NOT NULL,
        anc_date TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    conn.commit()
    conn.close()

# === Save a New User ===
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

# === Get User by ID ===
def get_user(user_id: int) -> Optional[Dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, age, lmp, edd, created_at FROM users WHERE id = ?", (user_id,))
    r = c.fetchone()
    conn.close()
    if not r:
        return None
    return {"id": r[0], "name": r[1], "age": r[2], "lmp": r[3], "edd": r[4], "created_at": r[5]}

# === Get User by Name ===
def get_user_by_name(name: str) -> Optional[Dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, age, lmp, edd, created_at FROM users WHERE name = ? ORDER BY created_at DESC LIMIT 1", (name,))
    r = c.fetchone()
    conn.close()
    if not r:
        return None
    return {"id": r[0], "name": r[1], "age": r[2], "lmp": r[3], "edd": r[4], "created_at": r[5]}

# === Save ANC Reminders ===
def save_reminders(name: str, anc_dates: List[str]) -> None:
    """Stores ANC visit dates for the given user."""
    user = get_user_by_name(name)
    if not user:
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.utcnow().isoformat()

    # Avoid duplicates if reminders already exist
    c.execute("DELETE FROM anc_reminders WHERE user_id = ?", (user["id"],))
    
    for i, dte in enumerate(anc_dates, start=1):
        c.execute("""
        INSERT INTO anc_reminders (user_id, visit_number, anc_date, status, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, (user["id"], i, str(dte), "pending", now))
    
    conn.commit()
    conn.close()

# === Retrieve ANC Reminders for a User ===
def get_reminders(name: str) -> List[Tuple[int, str, str]]:
    """Returns list of (visit_number, anc_date, status) for a user."""
    user = get_user_by_name(name)
    if not user:
        return []
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    SELECT visit_number, anc_date, status 
    FROM anc_reminders 
    WHERE user_id = ? 
    ORDER BY visit_number ASC
    """, (user["id"],))
    reminders = c.fetchall()
    conn.close()
    return reminders

# === Mark a Reminder as Done ===
def mark_reminder_done(name: str, anc_date: str) -> None:
    """Mark a specific ANC visit as completed."""
    user = get_user_by_name(name)
    if not user:
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    UPDATE anc_reminders 
    SET status = 'done'
    WHERE user_id = ? AND anc_date = ?
    """, (user["id"], anc_date))
    conn.commit()
    conn.close()

# === List All Users ===
def list_users() -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, age, lmp, edd, created_at FROM users ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "age": r[2], "lmp": r[3], "edd": r[4], "created_at": r[5]} for r in rows]
