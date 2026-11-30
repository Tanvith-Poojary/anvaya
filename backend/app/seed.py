from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
import sqlite3

from .database import create_connection


def seed_default_immunisations(
    conn: sqlite3.Connection,
    beneficiary_id: str,
    category: str,
    reference_date: Optional[date] = None,
) -> None:
    today = reference_date or date.today()
    now_iso = datetime.now(timezone.utc).isoformat()
    if category == "maternal_health":
        items = [
            (beneficiary_id, "Td-1 (Tetanus & Diphtheria)", "Early Pregnancy", "completed", (today - timedelta(days=45)).isoformat(), None, "First ANC dose given", now_iso),
            (beneficiary_id, "Td-2 / Booster", "4 weeks after Td-1", "due", None, (today + timedelta(days=5)).isoformat(), "Due at next ANC session", now_iso),
        ]
    elif category in {"child_health", "immunisation"}:
        items = [
            (beneficiary_id, "BCG", "At Birth", "completed", (today - timedelta(days=360)).isoformat(), None, "Birth dose completed", now_iso),
            (beneficiary_id, "OPV-1 / Pentavalent-1", "6 Weeks", "completed", (today - timedelta(days=300)).isoformat(), None, "Primary series", now_iso),
            (beneficiary_id, "OPV-3 / Pentavalent-3", "14 Weeks", "completed", (today - timedelta(days=240)).isoformat(), None, "Completed on schedule", now_iso),
            (beneficiary_id, "MR-1 (Measles-Rubella)", "9 Months", "completed", (today - timedelta(days=120)).isoformat(), None, "First MR dose", now_iso),
            (beneficiary_id, "DPT Booster-1 & OPV Booster", "16-24 Months", "due", None, (today + timedelta(days=4)).isoformat(), "Scheduled at Anganwadi centre", now_iso),
        ]
    else:
        return

    conn.executemany(
        """
        INSERT INTO immunisations (
            beneficiary_id, vaccine_name, recommended_age, status,
            administered_date, due_date, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        items,
    )


def _ensure_demo_immunisations(conn: sqlite3.Connection, today: date) -> None:
    existing_imm = conn.execute("SELECT COUNT(*) FROM immunisations").fetchone()[0]
    if existing_imm > 0:
        return
    rows = conn.execute("SELECT id, category FROM beneficiaries").fetchall()
    for row in rows:
        if row["category"] in {"maternal_health", "child_health", "immunisation"}:
            seed_default_immunisations(conn, row["id"], row["category"], reference_date=today)
    conn.commit()


def seed_database(
    conn: Optional[sqlite3.Connection] = None,
    reference_date: Optional[date] = None,
    db_path: Optional[Path] = None,
) -> bool:
    """
    Seed fictional demo beneficiaries, visits, follow-ups, and immunisations idempotently.
    Returns True if initial seeding was performed, False if beneficiary records already existed.
    """
    owns_conn = conn is None
    if owns_conn:
        conn = create_connection(db_path)

    assert conn is not None
    today = reference_date or date.today()
    try:
        existing_count = conn.execute("SELECT COUNT(*) FROM beneficiaries").fetchone()[0]
        if existing_count > 0:
            _ensure_demo_immunisations(conn, today)
            return False

        now_iso = datetime.now(timezone.utc).isoformat()

        today_str = today.isoformat()
        yesterday_str = (today - timedelta(days=1)).isoformat()
        three_days_ago = (today - timedelta(days=3)).isoformat()
        four_days_ago = (today - timedelta(days=4)).isoformat()
        two_days_ago = (today - timedelta(days=2)).isoformat()
        in_two_days = (today + timedelta(days=2)).isoformat()
        in_four_days = (today + timedelta(days=4)).isoformat()

        beneficiaries = [
            (
                "BEN-001",
                "Lakshmi",
                24,
                "Hebbale",
                "maternal_health",
                7,
                "Third trimester ANC monitoring. Taking IFA and calcium tablets regularly.",
                None,
                now_iso,
            ),
            (
                "BEN-002",
                "Meena",
                27,
                "Kallahalli",
                "maternal_health",
                5,
                "Second trimester ANC follow-up. Weight and blood pressure stable.",
                today_str,
                now_iso,
            ),
            (
                "BEN-003",
                "Ravi",
                2,
                "Hebbale",
                "child_health",
                None,
                "Child growth monitoring and nutrition guidance for family.",
                in_four_days,
                now_iso,
            ),
            (
                "BEN-004",
                "Asha",
                34,
                "Naganahalli",
                "general_followup",
                None,
                "Recovering from seasonal fever; follow-up BP and symptom check.",
                two_days_ago,
                now_iso,
            ),
            (
                "BEN-005",
                "Sita",
                22,
                "Kallahalli",
                "maternal_health",
                8,
                "Eighth month ANC check; birth preparedness and hospital transport discussed.",
                in_two_days,
                now_iso,
            ),
        ]

        conn.executemany(
            """
            INSERT INTO beneficiaries (
                id, name, age, village, category, pregnancy_months, notes, next_follow_up_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            beneficiaries,
        )

        sample_visits = [
            (
                "BEN-002",
                "Meena",
                yesterday_str,
                "maternal_health",
                5,
                "Checked haemoglobin report and reminded about iron-rich diet.",
                today_str,
                "confirmed",
                "Visited Meena yesterday, five months pregnant, follow-up due today.",
                "en-IN",
                now_iso,
            ),
            (
                "BEN-005",
                "Sita",
                today_str,
                "maternal_health",
                8,
                "Blood pressure normal. Scheduled hospital check-up in two days.",
                in_two_days,
                "confirmed",
                "Checked Sita today. Eight months pregnant, follow-up in two days.",
                "en-IN",
                now_iso,
            ),
            (
                "BEN-003",
                "Ravi",
                three_days_ago,
                "child_health",
                None,
                "Recorded weight gain; next immunisation and nutrition review in four days.",
                in_four_days,
                "confirmed",
                "Child health visit for Ravi three days ago.",
                "en-IN",
                now_iso,
            ),
            (
                "BEN-001",
                "Lakshmi",
                four_days_ago,
                "maternal_health",
                7,
                "Routine ANC check completed; mother feeling well.",
                four_days_ago,
                "confirmed",
                "Routine ANC visit for Lakshmi.",
                "en-IN",
                now_iso,
            ),
        ]

        visit_ids = []
        for visit in sample_visits:
            cur = conn.execute(
                """
                INSERT INTO visits (
                    beneficiary_id, beneficiary_name, visit_date, visit_category,
                    pregnancy_months, notes, follow_up_date, confirmation_status,
                    raw_transcript, language, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                visit,
            )
            visit_ids.append(cur.lastrowid)

        sample_followups = [
            (
                "BEN-002",
                "Meena",
                visit_ids[0],
                today_str,
                "ANC iron tablet & BP check",
                "maternal_health",
                "pending",
                None,
                now_iso,
            ),
            (
                "BEN-005",
                "Sita",
                visit_ids[1],
                in_two_days,
                "Eighth month ANC check-up",
                "maternal_health",
                "pending",
                None,
                now_iso,
            ),
            (
                "BEN-003",
                "Ravi",
                visit_ids[2],
                in_four_days,
                "Child nutrition & weight check",
                "child_health",
                "pending",
                None,
                now_iso,
            ),
            (
                "BEN-004",
                "Asha",
                None,
                two_days_ago,
                "Post-fever follow-up visit",
                "general_followup",
                "pending",
                None,
                now_iso,
            ),
            (
                "BEN-001",
                "Lakshmi",
                visit_ids[3],
                four_days_ago,
                "Previous ANC tablet distribution",
                "maternal_health",
                "completed",
                now_iso,
                now_iso,
            ),
        ]

        conn.executemany(
            """
            INSERT INTO follow_ups (
                beneficiary_id, beneficiary_name, visit_id, due_date,
                reason, category, status, completed_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_followups,
        )

        _ensure_demo_immunisations(conn, today)
        conn.commit()
        return True
    finally:
        if owns_conn:
            conn.close()
