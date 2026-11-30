import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from .config import DATABASE_PATH


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS beneficiaries (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    age INTEGER NULL,
    village TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'general_followup',
    pregnancy_months INTEGER NULL,
    notes TEXT NOT NULL DEFAULT '',
    next_follow_up_date TEXT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    beneficiary_id TEXT NOT NULL,
    beneficiary_name TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    visit_category TEXT NOT NULL DEFAULT 'general_followup',
    pregnancy_months INTEGER NULL,
    blood_pressure TEXT NULL,
    ifa_tablets INTEGER NULL,
    danger_signs TEXT NOT NULL DEFAULT '',
    risk_level TEXT NOT NULL DEFAULT 'normal',
    notes TEXT NOT NULL DEFAULT '',
    follow_up_date TEXT NULL,
    confirmation_status TEXT NOT NULL DEFAULT 'confirmed',
    raw_transcript TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'en-IN',
    created_at TEXT NOT NULL,
    FOREIGN KEY (beneficiary_id) REFERENCES beneficiaries (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS follow_ups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    beneficiary_id TEXT NOT NULL,
    beneficiary_name TEXT NOT NULL,
    visit_id INTEGER NULL,
    due_date TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'general_followup',
    status TEXT NOT NULL DEFAULT 'pending',
    completed_at TEXT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (beneficiary_id) REFERENCES beneficiaries (id) ON DELETE CASCADE,
    FOREIGN KEY (visit_id) REFERENCES visits (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS immunisations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    beneficiary_id TEXT NOT NULL,
    vaccine_name TEXT NOT NULL,
    recommended_age TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'due',
    administered_date TEXT NULL,
    due_date TEXT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (beneficiary_id) REFERENCES beneficiaries (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_visits_date ON visits(visit_date DESC);
CREATE INDEX IF NOT EXISTS idx_visits_beneficiary ON visits(beneficiary_id);
CREATE INDEX IF NOT EXISTS idx_followups_due ON follow_ups(due_date ASC, status);
CREATE INDEX IF NOT EXISTS idx_immunisations_ben ON immunisations(beneficiary_id);
"""


def _ensure_visit_clinical_columns(conn: sqlite3.Connection) -> None:
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(visits)").fetchall()}
    migrations = {
        "blood_pressure": "ALTER TABLE visits ADD COLUMN blood_pressure TEXT NULL",
        "ifa_tablets": "ALTER TABLE visits ADD COLUMN ifa_tablets INTEGER NULL",
        "danger_signs": "ALTER TABLE visits ADD COLUMN danger_signs TEXT NOT NULL DEFAULT ''",
        "risk_level": "ALTER TABLE visits ADD COLUMN risk_level TEXT NOT NULL DEFAULT 'normal'",
    }
    for col, sql in migrations.items():
        if col not in existing:
            conn.execute(sql)


def create_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path is not None else DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    conn = create_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        _ensure_visit_clinical_columns(conn)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_db_context(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    conn = create_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency yielding a SQLite connection."""
    with get_db_context() as conn:
        yield conn
