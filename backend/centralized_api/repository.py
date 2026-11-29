import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv('HTTP_CENTRALIZED_DB', str(ROOT / 'data' / 'http_centralized.db')))

@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=10)
    con.execute('PRAGMA busy_timeout=10000')
    con.execute('''CREATE TABLE IF NOT EXISTS securities (
        security_id TEXT PRIMARY KEY,
        nominal_value INTEGER NOT NULL CHECK(nominal_value >= 0),
        owner TEXT NOT NULL
    )''')
    con.commit()
    try:
        with con:
            yield con
    finally:
        con.close()

def fetch(con, security_id):
    row = con.execute('SELECT security_id, nominal_value, owner FROM securities WHERE security_id=?', (security_id,)).fetchone()
    return {'security_id': row[0], 'nominal_value': row[1], 'owner': row[2]} if row else None
