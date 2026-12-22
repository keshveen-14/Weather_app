import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_FILE = Path(os.environ.get("DB_PATH") or Path(__file__).parent / "data" / "weather.db")
DB_FILE.parent.mkdir(parents=True, exist_ok=True)

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    query      TEXT NOT NULL,            -- what the user typed
    name       TEXT NOT NULL,            -- resolved place name
    region     TEXT NOT NULL DEFAULT '',
    country    TEXT NOT NULL DEFAULT '',
    lat        REAL NOT NULL,
    lon        REAL NOT NULL,
    start_date TEXT NOT NULL,
    end_date   TEXT NOT NULL,
    temps      TEXT NOT NULL,            -- JSON array of {date,max,min,code}
    note       TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

FIELDS = ("query", "name", "region", "country", "lat", "lon", "start_date", "end_date", "note")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


with connect() as _conn:
    _conn.execute("PRAGMA journal_mode = WAL")
    _conn.execute(SCHEMA)


def hydrate(row):
    if row is None:
        return None
    record = dict(row)
    record["temps"] = json.loads(record["temps"])
    return record


def all_records():
    with connect() as conn:
        return [hydrate(r) for r in conn.execute("SELECT * FROM records ORDER BY id DESC")]


def get_record(record_id):
    with connect() as conn:
        return hydrate(conn.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone())


def create_record(r):
    values = [r[f] for f in FIELDS] + [json.dumps(r["temps"])]
    with connect() as conn:
        cur = conn.execute(
            f"INSERT INTO records ({','.join(FIELDS)},temps) VALUES ({','.join('?' * (len(FIELDS) + 1))})", values
        )
        record_id = cur.lastrowid
    return get_record(record_id)


def update_record(record_id, r):
    sets = ",".join(f"{f}=?" for f in FIELDS)
    values = [r[f] for f in FIELDS] + [json.dumps(r["temps"]), record_id]
    with connect() as conn:
        conn.execute(f"UPDATE records SET {sets},temps=?,updated_at=datetime('now') WHERE id=?", values)
    return get_record(record_id)


def delete_record(record_id):
    with connect() as conn:
        return conn.execute("DELETE FROM records WHERE id = ?", (record_id,)).rowcount > 0
