"""Storage. Uses SQLite by default, or PostgreSQL when PGHOST is set."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

USE_POSTGRES = bool(os.environ.get("PGHOST"))
SQLITE_FILE = Path(__file__).parent.parent / "runs.db"

INSERT = "INSERT INTO runs (data) VALUES (%s) RETURNING id"
SELECT_ONE = "SELECT data FROM runs WHERE id = %s"
SELECT_RECENT = "SELECT id, data FROM runs ORDER BY id DESC LIMIT 20"


def execute(sql, args=()):
    if USE_POSTGRES:
        import psycopg
        with psycopg.connect() as con:      # commits on success, then closes
            cur = con.execute(sql, args or None)
            return cur.fetchall() if cur.description else []
    with closing(sqlite3.connect(SQLITE_FILE)) as con, con:
        cur = con.execute(sql.replace("%s", "?"), args)
        return cur.fetchall()               # read before the commit


def init():
    if USE_POSTGRES:
        execute((Path(__file__).parent / "schema.sql").read_text())
    else:
        execute("CREATE TABLE IF NOT EXISTS runs "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)")


def decode(value):          # PostgreSQL returns a dict, SQLite returns text
    return value if isinstance(value, dict) else json.loads(value)


def save(run):
    return execute(INSERT, (json.dumps(run),))[0][0]


def get(run_id):
    rows = execute(SELECT_ONE, (run_id,))
    return {"id": run_id, **decode(rows[0][0])} if rows else None


def recent():
    return [{"id": i, **decode(data)} for i, data in execute(SELECT_RECENT)]
