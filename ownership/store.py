"""The review queue: proposals and decisions, kept in a local SQLite file."""
import hashlib
import json
import sqlite3
from datetime import datetime

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS proposals (
    key TEXT PRIMARY KEY,
    action TEXT, account_id TEXT, location_slug TEXT, title TEXT, reason TEXT,
    confidence REAL, confidence_label TEXT,
    old_values TEXT, new_values TEXT, note TEXT, evidence TEXT,
    status TEXT DEFAULT 'pending',   -- pending, applied, rejected, failed, obsolete
    created_at TEXT, decided_at TEXT, result TEXT
)"""
JSON_COLUMNS = ("old_values", "new_values", "evidence", "result")


def connect():
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute(SCHEMA)
    return db


def proposal_key(p: dict) -> str:
    """Same finding -> same key on every run. This is what makes re-runs safe."""
    identity = [p["action"], p["account_id"], p["location_slug"], json.dumps(p["new_values"], sort_keys=True)]
    return hashlib.sha1("|".join(identity).encode()).hexdigest()[:12]


def save_proposals(proposals: list[dict]) -> dict:
    """Add new proposals. Decided ones are never re-opened. Pending ones no longer found become obsolete."""
    db, now = connect(), datetime.now().isoformat(timespec="seconds")
    current_keys, added = set(), 0
    for p in proposals:
        key = proposal_key(p)
        current_keys.add(key)
        cursor = db.execute(
            "INSERT OR IGNORE INTO proposals (key, action, account_id, location_slug, title, reason, confidence,"
            " confidence_label, old_values, new_values, note, evidence, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (key, p["action"], p["account_id"], p["location_slug"], p["title"], p["reason"], p["confidence"],
             p["confidence_label"], json.dumps(p["old_values"]), json.dumps(p["new_values"]), p["note"],
             json.dumps(p["evidence"]), now))
        added += cursor.rowcount
    obsolete = 0
    for row in db.execute("SELECT key FROM proposals WHERE status = 'pending'").fetchall():
        if row["key"] not in current_keys:
            db.execute("UPDATE proposals SET status = 'obsolete', decided_at = ? WHERE key = ?", (now, row["key"]))
            obsolete += 1
    db.commit()
    return {"found": len(proposals), "new_in_queue": added, "already_known": len(proposals) - added,
            "pending_made_obsolete": obsolete}


def _to_dict(row) -> dict:
    p = dict(row)
    for column in JSON_COLUMNS:
        p[column] = json.loads(p[column]) if p[column] else None
    return p


def list_proposals(status: str | None = None) -> list[dict]:
    db = connect()
    query = "SELECT * FROM proposals" + (" WHERE status = ?" if status else "") + " ORDER BY action, title"
    return [_to_dict(r) for r in db.execute(query, (status,) if status else ())]


def get_proposal(key: str) -> dict:
    return _to_dict(connect().execute("SELECT * FROM proposals WHERE key = ?", (key,)).fetchone())


def set_status(key: str, status: str, result: dict | None = None):
    db = connect()
    db.execute("UPDATE proposals SET status = ?, decided_at = ?, result = ? WHERE key = ?",
               (status, datetime.now().isoformat(timespec="seconds"), json.dumps(result or {}), key))
    db.commit()


def counts() -> dict:
    return {r["status"]: r["n"] for r in connect().execute("SELECT status, COUNT(*) n FROM proposals GROUP BY status")}
