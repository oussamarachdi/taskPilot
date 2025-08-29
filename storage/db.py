import sqlite3
from pathlib import Path
from datetime import datetime
from settings import DB_PATH


SCHEMA = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# Initialize DB at import time (simple MVP)
with get_conn() as c:
    c.executescript(SCHEMA)


# Helpers
ISO = "%Y-%m-%dT%H:%M:%SZ"


def now_iso() -> str:
    return datetime.utcnow().strftime(ISO)