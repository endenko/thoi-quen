"""them_quen.db — schema + truy vấn SQLite (thuần thư viện chuẩn)."""

from __future__ import annotations

import os
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path


def fold(s: str) -> str:
    """Bỏ dấu tiếng Việt để tìm kiếm thân thiện: 'Đọc sách' -> 'doc sach'."""
    s = s.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if not unicodedata.combining(ch)).lower().strip()

SCHEMA = """
CREATE TABLE IF NOT EXISTS habits (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL UNIQUE,
    -- Các thứ trong tuần áp dụng, ISO: 1=Thứ 2 … 7=Chủ nhật. VD '12345' = ngày thường.
    schedule   TEXT    NOT NULL DEFAULT '1234567',
    created_at TEXT    NOT NULL DEFAULT (date('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS checkins (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day      TEXT    NOT NULL,           -- 'YYYY-MM-DD'
    note     TEXT    NOT NULL DEFAULT '',
    PRIMARY KEY (habit_id, day)
);

CREATE INDEX IF NOT EXISTS idx_checkins_day ON checkins(day);
"""


def db_path() -> Path:
    return Path(os.environ.get("THOIQUEN_DB", str(Path.home() / ".thoi-quen.db")))


def connect() -> sqlite3.Connection:
    path = db_path()
    if path.parent and str(path.parent) != ".":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


# ----------------------------- Habits -----------------------------
def add_habit(conn: sqlite3.Connection, name: str, schedule: str) -> int:
    cur = conn.execute(
        "INSERT INTO habits(name, schedule) VALUES (?, ?)", (name.strip(), schedule)
    )
    conn.commit()
    return cur.lastrowid


def list_habits(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return list(conn.execute("SELECT * FROM habits ORDER BY id"))


def get_habit(conn: sqlite3.Connection, ref: str) -> sqlite3.Row | None:
    """Tìm theo id, hoặc theo tên (không phân biệt hoa thường VÀ không phân biệt dấu).

    Ví dụ 'doc sach' khớp «Đọc sách 20 phút».
    """
    if ref.isdigit():
        row = conn.execute("SELECT * FROM habits WHERE id = ?", (int(ref),)).fetchone()
        if row:
            return row
    needle = fold(ref)
    if not needle:
        return None
    habits = list(conn.execute("SELECT * FROM habits ORDER BY id"))
    # ưu tiên khớp chính xác sau khi bỏ dấu, sau đó mới đến khớp một phần
    for h in habits:
        if fold(h["name"]) == needle:
            return h
    for h in habits:
        if needle in fold(h["name"]):
            return h
    return None


def remove_habit(conn: sqlite3.Connection, habit_id: int) -> None:
    conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    conn.commit()


# ----------------------------- Check-ins -----------------------------
def check_in(conn: sqlite3.Connection, habit_id: int, day: date, note: str = "") -> bool:
    """Ghi nhận hoàn thành. Trả về True nếu mới thêm, False nếu đã có."""
    try:
        conn.execute(
            "INSERT INTO checkins(habit_id, day, note) VALUES (?,?,?)",
            (habit_id, day.isoformat(), note),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def undo_check_in(conn: sqlite3.Connection, habit_id: int, day: date) -> bool:
    cur = conn.execute(
        "DELETE FROM checkins WHERE habit_id = ? AND day = ?",
        (habit_id, day.isoformat()),
    )
    conn.commit()
    return cur.rowcount > 0


def checked_days(conn: sqlite3.Connection, habit_id: int, since: date | None = None) -> set[date]:
    sql = "SELECT day FROM checkins WHERE habit_id = ?"
    args: list = [habit_id]
    if since:
        sql += " AND day >= ?"
        args.append(since.isoformat())
    return {date.fromisoformat(r["day"]) for r in conn.execute(sql, args)}


def all_checkins(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return list(conn.execute(
        """SELECT h.name, c.day, c.note
             FROM checkins c JOIN habits h ON h.id = c.habit_id
            ORDER BY c.day, h.id"""))
