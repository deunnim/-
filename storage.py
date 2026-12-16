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
PLANTS = {
    "sprout": ("🌱", "새싹", 5), "tulip": ("🌷", "튤립", 15),
    "daisy": ("🌼", "데이지", 30), "herb": ("🌿", "허브", 60),
    "sunflower": ("🌻", "해바라기", 100), "cherry": ("🌸", "벚꽃", 150),
}
GARDEN_SIZE = 12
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
CREATE TABLE IF NOT EXISTS plants (
    id INTEGER PRIMARY KEY,
    handle TEXT NOT NULL REFERENCES accounts(handle),
    species TEXT NOT NULL,
    price INTEGER NOT NULL,
    slot INTEGER CHECK(slot BETWEEN 0 AND 11),
    UNIQUE(handle, slot)
);
CREATE TABLE IF NOT EXISTS practice_details (
    handle TEXT NOT NULL,
    event_id TEXT NOT NULL,
    deck TEXT NOT NULL,
    day TEXT NOT NULL,
    number INTEGER NOT NULL,
    remembered INTEGER NOT NULL,
    mode TEXT NOT NULL,
    practiced_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(handle, event_id),
    FOREIGN KEY(handle, event_id) REFERENCES practice_events(handle, event_id)
);
CREATE INDEX IF NOT EXISTS details_deck_day ON practice_details(deck, day, handle);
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


def record_practice(handle, deck, card, remembered, event_id, mode):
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
        db.execute(
            "INSERT INTO practice_details(handle, event_id, deck, day, number, remembered, mode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)", (handle, event_id, deck, *card, int(remembered), mode),
        )
    return reward


def buy_plant(handle, species):
    _, _, price = PLANTS[species]
    with closing(connect()) as db, db:
        purchase = db.execute(
            "UPDATE accounts SET stars = stars - ? WHERE handle = ? AND stars >= ?",
            (price, handle, price),
        )
        if purchase.rowcount != 1:
            return False
        db.execute("INSERT INTO plants(handle, species, price) VALUES (?, ?, ?)",
                   (handle, species, price))
    return True


def garden(handle):
    with closing(connect()) as db:
        return db.execute(
            "SELECT id, species, slot FROM plants WHERE handle = ? ORDER BY id", (handle,),
        ).fetchall()


def place_plant(handle, plant_id, slot):
    if slot is not None and not 0 <= slot < GARDEN_SIZE:
        return False
    with closing(connect()) as db, db:
        result = db.execute(
            "UPDATE OR IGNORE plants SET slot = ? WHERE id = ? AND handle = ?",
            (slot, plant_id, handle),
        )
        return result.rowcount == 1


def leaderboard():
    with closing(connect()) as db:
        return db.execute("""
            WITH standings AS (
                SELECT nickname, stars + COALESCE(spent, 0) AS earned
                FROM accounts LEFT JOIN (
                    SELECT handle, SUM(price) AS spent FROM plants GROUP BY handle
                ) USING(handle)
            )
            SELECT DENSE_RANK() OVER (ORDER BY earned DESC), nickname, earned
            FROM standings WHERE earned > 0
            ORDER BY earned DESC, nickname COLLATE NOCASE
        """).fetchall()


def teacher_summary(deck, day):
    with closing(connect()) as db:
        return db.execute("""
            WITH cards AS (
                SELECT handle, COUNT(*) AS practiced, SUM(status = 'known') AS known
                FROM progress WHERE deck = ? AND (? = '' OR day = ?) GROUP BY handle
            ), attempts AS (
                SELECT handle, COUNT(*) AS attempts, MAX(practiced_at) AS last_seen
                FROM practice_details WHERE deck = ? AND (? = '' OR day = ?) GROUP BY handle
            )
            SELECT nickname, COALESCE(practiced, 0), COALESCE(known, 0),
                   COALESCE(practiced - known, 0), COALESCE(attempts, 0), last_seen
            FROM accounts LEFT JOIN cards USING(handle) LEFT JOIN attempts USING(handle)
            ORDER BY practiced DESC, nickname COLLATE NOCASE
        """, (deck, day, day, deck, day, day)).fetchall()


def teacher_cards(deck, day, nickname):
    with closing(connect()) as db:
        return db.execute("""
            SELECT day, number, status
            FROM progress JOIN accounts USING(handle)
            WHERE deck = ? AND (? = '' OR day = ?) AND nickname = ?
            ORDER BY day, number
        """, (deck, day, day, nickname)).fetchall()
