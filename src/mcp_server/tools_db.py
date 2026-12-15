import json
import re
import sqlite3

from src.config import DB_PATH

MAX_ROWS = 50


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
    conn.execute("PRAGMA query_only = ON")
    return conn


def get_schema() -> str:
    if not DB_PATH.exists():
        return "Erreur : base absente (lancer python scripts/seed_db.py)."
    with _connect() as conn:
        rows = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL").fetchall()
    return "\n".join(r[0] for r in rows)


def run_select(sql: str, params=None) -> str:
    if not DB_PATH.exists():
        return "Erreur : base absente (lancer python scripts/seed_db.py)."
    sql = sql.strip().rstrip(";").strip()
    if ";" in sql or not re.match(r"(?is)^select\b", sql):
        return "Erreur : une seule requête SELECT est autorisée."
    try:
        with _connect() as conn:
            cur = conn.execute(sql, tuple(params or []))
            cols = [d[0] for d in cur.description]
            rows = cur.fetchmany(MAX_ROWS)
    except Exception as e:
        return f"Erreur SQL : {e}"
    return json.dumps({"colonnes": cols, "lignes": rows, "limite": MAX_ROWS},
                      ensure_ascii=False)
