import sqlite3
from typing import Optional
import numpy as np

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  role TEXT NOT NULL,
  start_hour INTEGER NOT NULL DEFAULT 0,
  end_hour INTEGER NOT NULL DEFAULT 24,
  valid_until TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS embeddings(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  vec BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS logs(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  user_id INTEGER,
  name TEXT NOT NULL,
  role TEXT,
  zone TEXT NOT NULL,
  score REAL,
  granted INTEGER NOT NULL,
  reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def _ts():
    return config.now().strftime("%Y-%m-%d %H:%M:%S")


def connect(path=None) -> sqlite3.Connection:
    path = path or config.DB_PATH
    if str(path) != ":memory:":
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(SCHEMA)
    return con


def add_user(con, name, role, start_hour=0, end_hour=24, valid_until=None) -> int:
    cur = con.execute(
        "INSERT INTO users(name,role,start_hour,end_hour,valid_until,created) VALUES(?,?,?,?,?,?)",
        (name.strip(), role, start_hour, end_hour, valid_until, _ts()))
    con.commit()
    return cur.lastrowid


def add_embedding(con, user_id: int, vec):
    con.execute("INSERT INTO embeddings(user_id,vec) VALUES(?,?)",
                (user_id, np.asarray(vec, dtype=np.float32).tobytes()))
    con.commit()


def all_embeddings(con):
    rows = con.execute(
        "SELECT e.user_id, e.vec FROM embeddings e JOIN users u ON u.id=e.user_id WHERE u.active=1"
    ).fetchall()
    return [(r["user_id"], np.frombuffer(r["vec"], dtype=np.float32).reshape(1, -1)) for r in rows]


def find_user(con, name, role) -> Optional[sqlite3.Row]:
    return con.execute("SELECT * FROM users WHERE name=? AND role=?", (name.strip(), role)).fetchone()


def get_user(con, user_id) -> Optional[sqlite3.Row]:
    return con.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def list_users(con):
    return con.execute(
        "SELECT u.*, (SELECT COUNT(*) FROM embeddings e WHERE e.user_id=u.id) AS samples "
        "FROM users u ORDER BY u.id").fetchall()


def set_active(con, user_id, active: bool):
    con.execute("UPDATE users SET active=? WHERE id=?", (1 if active else 0, user_id))
    con.commit()


def delete_user(con, user_id):
    con.execute("DELETE FROM users WHERE id=?", (user_id,))
    con.commit()


def log_event(con, user_id, name, role, zone, score, granted, reason):
    con.execute(
        "INSERT INTO logs(ts,user_id,name,role,zone,score,granted,reason) VALUES(?,?,?,?,?,?,?,?)",
        (_ts(), user_id, name, role, zone, None if score is None else float(score),
         1 if granted else 0, reason))
    con.commit()


def recent_logs(con, limit=500):
    return con.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def get_setting(con, key, default=""):
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default


def set_setting(con, key, value):
    con.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
    con.commit()
