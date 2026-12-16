import hashlib
import hmac
import os
import re
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path

ROUNDS = 600_000
DB_PATH = Path(os.environ.get("VOCAB_DB_PATH", Path(__file__).with_name("vocab_garden.sqlite3")))
SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    handle TEXT PRIMARY KEY,
    nickname TEXT NOT NULL,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL,
    stars INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS progress (
    handle TEXT NOT NULL REFERENCES accounts(handle),
    deck TEXT NOT NULL,
    day TEXT NOT NULL,
    number INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('known', 'retry')),
    PRIMARY KEY (handle, deck, day, number)
);
CREATE TABLE IF NOT EXISTS practice_events (
    handle TEXT NOT NULL REFERENCES accounts(handle),
    event_id TEXT NOT NULL,
    PRIMARY KEY (handle, event_id)
);
"""


def initialize():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db:
        db.executescript(SCHEMA)


def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def nickname_key(nickname):
    display = unicodedata.normalize("NFKC", nickname).strip()
    if not re.fullmatch(r"[A-Za-z0-9가-힣_]{2,20}", display):
        raise ValueError("닉네임은 한글·영문·숫자·밑줄로 2~20자까지 입력해 주세요.")
    return display, display.casefold()


def available(nickname):
    _, handle = nickname_key(nickname)
    with closing(connect()) as db:
        return db.execute("SELECT 1 FROM accounts WHERE handle = ?", (handle,)).fetchone() is None


def derive(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ROUNDS)


def register(nickname, password):
    display, handle = nickname_key(nickname)
    if not 6 <= len(password) <= 128:
        raise ValueError("비밀번호는 6~128자로 입력해 주세요.")
    salt = os.urandom(16)
    with closing(connect()) as db, db:
        result = db.execute(
            "INSERT INTO accounts(handle, nickname, salt, password_hash) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(handle) DO NOTHING", (handle, display, salt, derive(password, salt)),
        )
        if result.rowcount != 1:
            raise ValueError("이미 사용 중인 닉네임이에요.")
    return handle, display


def authenticate(nickname, password):
    try:
        _, handle = nickname_key(nickname)
    except ValueError:
        return None
    if not 6 <= len(password) <= 128:
        return None
    with closing(connect()) as db:
        account = db.execute(
            "SELECT nickname, salt, password_hash FROM accounts WHERE handle = ?", (handle,),
        ).fetchone()
    salt, expected = account[1:] if account else (bytes(16), bytes(32))
    if hmac.compare_digest(derive(password, salt), expected) and account:
        return handle, account[0]
    return None


def profile(handle, deck):
    with closing(connect()) as db:
        stars = db.execute("SELECT stars FROM accounts WHERE handle = ?", (handle,)).fetchone()[0]
        records = {(day, number): status for day, number, status in db.execute(
            "SELECT day, number, status FROM progress WHERE handle = ? AND deck = ?", (handle, deck),
        )}
    return stars, records


def record_practice(handle, deck, card, remembered, event_id):
    reward = 2 if remembered else 1
    with closing(connect()) as db, db:
        event = db.execute(
            "INSERT INTO practice_events VALUES (?, ?) ON CONFLICT DO NOTHING", (handle, event_id),
        )
        if event.rowcount == 0:
            return 0
        db.execute(
            "INSERT INTO progress VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(handle, deck, day, number) DO UPDATE SET status = excluded.status",
            (handle, deck, *card, "known" if remembered else "retry"),
        )
        db.execute("UPDATE accounts SET stars = stars + ? WHERE handle = ?", (reward, handle))
    return reward
