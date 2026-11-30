from datetime import date, datetime, timedelta, timezone
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    BeneficiaryCreate,
    BeneficiaryDetailOut,
    BeneficiaryOut,
    DailyBriefingOut,
    DashboardStatsOut,
    FollowUpOut,
    ImmunisationOut,
    VisitCreate,
    VisitOut,
    VisitUpdate,
    WorkReportOut,
)
from .parser import KnownBeneficiary
from .seed import seed_default_immunisations


def _row_to_beneficiary(row: sqlite3.Row) -> BeneficiaryOut:
    return BeneficiaryOut(
        id=row["id"],
        name=row["name"],
        age=row["age"],
        village=row["village"],
        category=row["category"],
        pregnancy_months=row["pregnancy_months"],
        notes=row["notes"],
        next_follow_up_date=row["next_follow_up_date"],
        created_at=row["created_at"],
    )


def _row_to_visit(row: sqlite3.Row) -> VisitOut:
    keys = row.keys()
    return VisitOut(
        id=row["id"],
        beneficiary_id=row["beneficiary_id"],
        beneficiary_name=row["beneficiary_name"],
        visit_date=row["visit_date"],
        visit_category=row["visit_category"],
        pregnancy_months=row["pregnancy_months"],
        blood_pressure=row["blood_pressure"] if "blood_pressure" in keys else None,
        ifa_tablets=row["ifa_tablets"] if "ifa_tablets" in keys else None,
        danger_signs=row["danger_signs"] if "danger_signs" in keys else "",
        risk_level=row["risk_level"] if "risk_level" in keys else "normal",
        notes=row["notes"],
        follow_up_date=row["follow_up_date"],
        confirmation_status=row["confirmation_status"],
        raw_transcript=row["raw_transcript"],
        language=row["language"],
        created_at=row["created_at"],
    )


def _row_to_immunisation(row: sqlite3.Row) -> ImmunisationOut:
    return ImmunisationOut(
        id=row["id"],
        beneficiary_id=row["beneficiary_id"],
        vaccine_name=row["vaccine_name"],
        recommended_age=row["recommended_age"],
        status=row["status"],
        administered_date=row["administered_date"],
        due_date=row["due_date"],
        notes=row["notes"],
        created_at=row["created_at"],
    )


def compute_followup_bucket(due_date_str: str, status: str, today: date) -> str:
    if status == "completed":
        return "completed"
    today_str = today.isoformat()
    if due_date_str < today_str:
        return "overdue"
    if due_date_str == today_str:
        return "due_today"
    return "upcoming"


def _row_to_followup(row: sqlite3.Row, today: date) -> FollowUpOut:
    bucket = compute_followup_bucket(row["due_date"], row["status"], today)
    return FollowUpOut(
        id=row["id"],
        beneficiary_id=row["beneficiary_id"],
        beneficiary_name=row["beneficiary_name"],
        visit_id=row["visit_id"],
        due_date=row["due_date"],
        reason=row["reason"],
        category=row["category"],
        status=row["status"],
        bucket=bucket,  # type: ignore[arg-type]
        completed_at=row["completed_at"],
        created_at=row["created_at"],
    )


def list_known_beneficiaries(conn: sqlite3.Connection) -> List[KnownBeneficiary]:
    rows = conn.execute(
        "SELECT id, name, category, pregnancy_months FROM beneficiaries ORDER BY name ASC"
    ).fetchall()
    return [
        KnownBeneficiary(
            id=r["id"],
            name=r["name"],
            category=r["category"],
            pregnancy_months=r["pregnancy_months"],
        )
        for r in rows
    ]


def generate_next_beneficiary_id(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT id FROM beneficiaries").fetchall()
    max_num = 0
    for row in rows:
        bid = str(row["id"])
        if bid.startswith("BEN-"):
            suffix = bid[4:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"BEN-{max_num + 1:03d}"


def create_beneficiary_record(
    conn: sqlite3.Connection, payload: BeneficiaryCreate
) -> BeneficiaryOut:
    new_id = generate_next_beneficiary_id(conn)
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO beneficiaries (
            id, name, age, village, category, pregnancy_months, notes, next_follow_up_date, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            new_id,
            payload.name.strip(),
            payload.age,
            payload.village.strip(),
            payload.category,
            payload.pregnancy_months,
            payload.notes.strip(),
            payload.next_follow_up_date,
            now_iso,
        ),
    )
    seed_default_immunisations(conn, new_id, payload.category)
    conn.commit()
    row = conn.execute("SELECT * FROM beneficiaries WHERE id = ?", (new_id,)).fetchone()
    return _row_to_beneficiary(row)


def list_beneficiaries_records(
    conn: sqlite3.Connection, search: Optional[str] = None
) -> List[BeneficiaryOut]:
    if search and search.strip():
        q = f"%{search.strip()}%"
        rows = conn.execute(
            """
            SELECT * FROM beneficiaries
            WHERE name LIKE ? OR village LIKE ? OR id LIKE ? OR category LIKE ?
            ORDER BY name ASC
            """,
            (q, q, q, q),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM beneficiaries ORDER BY name ASC").fetchall()
    return [_row_to_beneficiary(r) for r in rows]


def get_beneficiary_detail_record(
    conn: sqlite3.Connection,
    beneficiary_id: str,
    reference_date: Optional[date] = None,
) -> Optional[BeneficiaryDetailOut]:
    today = reference_date or date.today()
    row = conn.execute("SELECT * FROM beneficiaries WHERE id = ?", (beneficiary_id,)).fetchone()
    if row is None:
        return None
    visit_rows = conn.execute(
        "SELECT * FROM visits WHERE beneficiary_id = ? ORDER BY visit_date DESC, id DESC",
        (beneficiary_id,),
    ).fetchall()
    followup_rows = conn.execute(
        "SELECT * FROM follow_ups WHERE beneficiary_id = ? ORDER BY status ASC, due_date ASC",
        (beneficiary_id,),
    ).fetchall()
    imm_rows = conn.execute(
        "SELECT * FROM immunisations WHERE beneficiary_id = ? ORDER BY status DESC, id ASC",
        (beneficiary_id,),
    ).fetchall()
    base = _row_to_beneficiary(row)
    return BeneficiaryDetailOut(
        **base.model_dump(),
        visits=[_row_to_visit(v) for v in visit_rows],
        follow_ups=[_row_to_followup(f, today) for f in followup_rows],
        immunisations=[_row_to_immunisation(im) for im in imm_rows],
    )


def complete_immunisation_record(
    conn: sqlite3.Connection,
    beneficiary_id: str,
    immunisation_id: int,
    reference_date: Optional[date] = None,
) -> Optional[ImmunisationOut]:
    today = reference_date or date.today()
    row = conn.execute(
        "SELECT * FROM immunisations WHERE id = ? AND beneficiary_id = ?",
        (immunisation_id, beneficiary_id),
    ).fetchone()
    if row is None:
        return None
    conn.execute(
        "UPDATE immunisations SET status = 'completed', administered_date = ? WHERE id = ?",
        (today.isoformat(), immunisation_id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM immunisations WHERE id = ?", (immunisation_id,)).fetchone()
    return _row_to_immunisation(updated)


def find_beneficiary_by_name(
    conn: sqlite3.Connection, name: str
) -> Optional[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM beneficiaries WHERE LOWER(name) = LOWER(?) LIMIT 1",
        (name.strip(),),
    ).fetchone()


def refresh_beneficiary_next_followup(conn: sqlite3.Connection, beneficiary_id: str) -> None:
    row = conn.execute(
        """
        SELECT due_date FROM follow_ups
        WHERE beneficiary_id = ? AND status = 'pending'
        ORDER BY due_date ASC
        LIMIT 1
        """,
        (beneficiary_id,),
    ).fetchone()
    next_date = row["due_date"] if row else None
    conn.execute(
        "UPDATE beneficiaries SET next_follow_up_date = ? WHERE id = ?",
        (next_date, beneficiary_id),
    )


class DuplicateVisitError(Exception):
    """Raised when a similar visit record already exists and allow_duplicate is False."""

    def __init__(self, matching_visits: List[VisitOut]):
        self.matching_visits = matching_visits
        super().__init__("A similar visit record already exists. Would you like to review it?")


def find_duplicate_visits(
    conn: sqlite3.Connection,
    beneficiary_id: Optional[str],
    beneficiary_name: str,
    visit_date: str,
) -> List[VisitOut]:
    target_dt = date.fromisoformat(visit_date)
    min_date = (target_dt - timedelta(days=1)).isoformat()
    max_date = (target_dt + timedelta(days=1)).isoformat()
    if beneficiary_id:
        rows = conn.execute(
            """
            SELECT * FROM visits
            WHERE beneficiary_id = ? AND visit_date BETWEEN ? AND ?
            ORDER BY visit_date DESC, id DESC
            """,
            (beneficiary_id, min_date, max_date),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT * FROM visits
            WHERE LOWER(beneficiary_name) = LOWER(?) AND visit_date BETWEEN ? AND ?
            ORDER BY visit_date DESC, id DESC
            """,
            (beneficiary_name.strip(), min_date, max_date),
        ).fetchall()
    return [_row_to_visit(r) for r in rows]


def create_confirmed_visit_record(
    conn: sqlite3.Connection, payload: VisitCreate
) -> Tuple[VisitOut, Optional[FollowUpOut], bool]:
    """
    Persist a visit ONLY when payload.confirmed is True.
    Returns (VisitOut, created FollowUpOut or None, created_new_beneficiary).
    """
    if not payload.confirmed:
        raise ValueError("Explicit confirmation is required before saving a visit.")

    created_new_beneficiary = False
    beneficiary_row: Optional[sqlite3.Row] = None

    if payload.beneficiary_id:
        beneficiary_row = conn.execute(
            "SELECT * FROM beneficiaries WHERE id = ?", (payload.beneficiary_id,)
        ).fetchone()

    if beneficiary_row is None:
        beneficiary_row = find_beneficiary_by_name(conn, payload.beneficiary_name)

    now_iso = datetime.now(timezone.utc).isoformat()
    today = date.today()

    if beneficiary_row is None:
        if not payload.create_new_beneficiary:
            raise LookupError(
                f"Beneficiary '{payload.beneficiary_name}' does not exist. Confirm creating a new beneficiary profile first."
            )
        new_ben = create_beneficiary_record(
            conn,
            BeneficiaryCreate(
                name=payload.beneficiary_name.strip(),
                age=payload.new_beneficiary_age,
                village=payload.new_beneficiary_village.strip() or "Field Area",
                category=payload.visit_category,
                pregnancy_months=payload.pregnancy_months,
                notes=payload.notes.strip(),
                next_follow_up_date=payload.follow_up_date,
            ),
        )
        beneficiary_id = new_ben.id
        beneficiary_name = new_ben.name
        created_new_beneficiary = True
    else:
        beneficiary_id = beneficiary_row["id"]
        beneficiary_name = beneficiary_row["name"]
        if not payload.allow_duplicate:
            dupes = find_duplicate_visits(
                conn,
                beneficiary_id=beneficiary_id,
                beneficiary_name=beneficiary_name,
                visit_date=payload.visit_date,
            )
            if dupes:
                raise DuplicateVisitError(dupes)
        if payload.pregnancy_months is not None:
            conn.execute(
                "UPDATE beneficiaries SET pregnancy_months = ?, category = ? WHERE id = ?",
                (payload.pregnancy_months, payload.visit_category, beneficiary_id),
            )

    cur = conn.execute(
        """
        INSERT INTO visits (
            beneficiary_id, beneficiary_name, visit_date, visit_category,
            pregnancy_months, blood_pressure, ifa_tablets, danger_signs, risk_level,
            notes, follow_up_date, confirmation_status,
            raw_transcript, language, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            beneficiary_id,
            beneficiary_name,
            payload.visit_date,
            payload.visit_category,
            payload.pregnancy_months,
            payload.blood_pressure.strip() if payload.blood_pressure else None,
            payload.ifa_tablets,
            payload.danger_signs.strip(),
            payload.risk_level,
            payload.notes.strip(),
            payload.follow_up_date,
            "confirmed",
            payload.raw_transcript.strip(),
            payload.language,
            now_iso,
        ),
    )
    visit_id = cur.lastrowid

    created_followup: Optional[FollowUpOut] = None
    if payload.follow_up_date:
        reason = (
            (payload.follow_up_reason or "").strip()
            or payload.notes.strip()
            or f"Follow-up check-up for {beneficiary_name}"
        )
        f_cur = conn.execute(
            """
            INSERT INTO follow_ups (
                beneficiary_id, beneficiary_name, visit_id, due_date,
                reason, category, status, completed_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL, ?)
            """,
            (
                beneficiary_id,
                beneficiary_name,
                visit_id,
                payload.follow_up_date,
                reason,
                payload.visit_category,
                now_iso,
            ),
        )
        refresh_beneficiary_next_followup(conn, beneficiary_id)
        f_row = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (f_cur.lastrowid,)).fetchone()
        created_followup = _row_to_followup(f_row, today)

    conn.commit()
    v_row = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
    return _row_to_visit(v_row), created_followup, created_new_beneficiary


def update_confirmed_visit_record(
    conn: sqlite3.Connection, visit_id: int, payload: VisitUpdate
) -> Optional[VisitOut]:
    if not payload.confirmed:
        raise ValueError("Explicit confirmation is required before updating a visit.")
    existing = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
    if existing is None:
        return None

    new_date = payload.visit_date if payload.visit_date is not None else existing["visit_date"]
    new_cat = payload.visit_category if payload.visit_category is not None else existing["visit_category"]
    new_preg = payload.pregnancy_months if payload.pregnancy_months is not None else existing["pregnancy_months"]
    new_bp = payload.blood_pressure if payload.blood_pressure is not None else existing["blood_pressure"]
    new_ifa = payload.ifa_tablets if payload.ifa_tablets is not None else existing["ifa_tablets"]
    new_danger = payload.danger_signs if payload.danger_signs is not None else existing["danger_signs"]
    new_risk = payload.risk_level if payload.risk_level is not None else existing["risk_level"]
    new_notes = payload.notes.strip() if payload.notes is not None else existing["notes"]
    new_fup = payload.follow_up_date if payload.follow_up_date is not None else existing["follow_up_date"]

    conn.execute(
        """
        UPDATE visits SET
            visit_date = ?, visit_category = ?, pregnancy_months = ?,
            blood_pressure = ?, ifa_tablets = ?, danger_signs = ?, risk_level = ?,
            notes = ?, follow_up_date = ?
        WHERE id = ?
        """,
        (
            new_date,
            new_cat,
            new_preg,
            new_bp,
            new_ifa,
            new_danger,
            new_risk,
            new_notes,
            new_fup,
            visit_id,
        ),
    )

    if payload.pregnancy_months is not None:
        conn.execute(
            "UPDATE beneficiaries SET pregnancy_months = ? WHERE id = ?",
            (payload.pregnancy_months, existing["beneficiary_id"]),
        )

    if payload.follow_up_date is not None:
        f_row = conn.execute(
            "SELECT id FROM follow_ups WHERE visit_id = ? AND status = 'pending' LIMIT 1",
            (visit_id,),
        ).fetchone()
        if f_row:
            conn.execute(
                "UPDATE follow_ups SET due_date = ?, reason = ? WHERE id = ?",
                (payload.follow_up_date, new_notes or "Updated follow-up", f_row["id"]),
            )
        else:
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO follow_ups (
                    beneficiary_id, beneficiary_name, visit_id, due_date,
                    reason, category, status, completed_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL, ?)
                """,
                (
                    existing["beneficiary_id"],
                    existing["beneficiary_name"],
                    visit_id,
                    payload.follow_up_date,
                    new_notes or f"Follow-up for {existing['beneficiary_name']}",
                    new_cat,
                    now_iso,
                ),
            )
        refresh_beneficiary_next_followup(conn, existing["beneficiary_id"])

    conn.commit()
    updated = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
    return _row_to_visit(updated)


def get_daily_briefing(
    conn: sqlite3.Connection,
    language: str = "en-IN",
    reference_date: Optional[date] = None,
    current_hour: Optional[int] = None,
) -> DailyBriefingOut:
    today = reference_date or date.today()
    hour = current_hour if current_hour is not None else datetime.now().hour
    if hour < 12:
        greeting = "Good morning!"
    elif hour < 17:
        greeting = "Good afternoon!"
    else:
        greeting = "Good evening!"

    all_followups = list_followups_records(conn, reference_date=today)
    planned_today = [f for f in all_followups if f.bucket == "due_today"]
    overdue = [f for f in all_followups if f.bucket == "overdue"]
    pending = [f for f in all_followups if f.status == "pending"]
    recent_visits = list_visits_records(conn, limit=5)

    if language == "hi-IN":
        spoken = (
            f"नमस्ते! आज आपकी {len(planned_today)} निर्धारित विज़िट हैं, "
            f"{len(pending)} बकाया फ़ॉलो-अप हैं, और {len(overdue)} समय से अधिक लंबित हैं। "
            f"क्या आप सूची सुनना चाहेंगी?"
        )
    elif language == "kn-IN":
        spoken = (
            f"ನಮಸ್ಕಾರ! ಇಂದು ನಿಮಗೆ {len(planned_today)} ನಿಗದಿತ ಭೇಟಿಗಳಿವೆ, "
            f"{len(pending)} ಬಾಕಿ ಫಾಲೋ-ಅಪ್‌ಗಳಿವೆ, ಮತ್ತು {len(overdue)} ಅವಧಿ ಮೀರಿದವುಗಳಿವೆ. "
            f"ಪಟ್ಟಿಯನ್ನು ಕೇಳಲು ಬಯಸುತ್ತೀರಾ?"
        )
    else:
        spoken = (
            f"{greeting} You have {len(planned_today)} planned visit{'s' if len(planned_today) != 1 else ''} today, "
            f"{len(pending)} pending follow-up{'s' if len(pending) != 1 else ''}, "
            f"and {len(overdue)} overdue reminder{'s' if len(overdue) != 1 else ''}. "
            f"Would you like to hear the list?"
        )

    return DailyBriefingOut(
        greeting=greeting,
        today_date=today.isoformat(),
        planned_today_count=len(planned_today),
        pending_followups_count=len(pending),
        overdue_count=len(overdue),
        recently_completed_count=len(recent_visits),
        spoken_briefing=spoken,
        planned_today=planned_today,
        overdue_reminders=overdue,
        recently_completed=recent_visits,
    )


def generate_work_report(
    conn: sqlite3.Connection,
    period: str = "weekly",
    reference_date: Optional[date] = None,
) -> WorkReportOut:
    today = reference_date or date.today()
    days_back = 0 if period == "daily" else 6
    start_date = (today - timedelta(days=days_back)).isoformat()
    end_date = today.isoformat()

    rows = conn.execute(
        """
        SELECT * FROM visits
        WHERE visit_date BETWEEN ? AND ?
        ORDER BY visit_date DESC, id DESC
        """,
        (start_date, end_date),
    ).fetchall()
    visits = [_row_to_visit(r) for r in rows]

    breakdown: Dict[str, int] = {
        "maternal_health": 0,
        "child_health": 0,
        "immunisation": 0,
        "general_followup": 0,
    }
    for v in visits:
        breakdown[v.visit_category] = breakdown.get(v.visit_category, 0) + 1

    all_followups = list_followups_records(conn, reference_date=today)
    completed_in_period = [
        f for f in all_followups
        if f.status == "completed" and (f.completed_at or "")[:10] >= start_date
    ]
    pending_items = [f for f in all_followups if f.status == "pending"]
    overdue_items = [f for f in all_followups if f.bucket == "overdue"]

    label = "daily" if period == "daily" else "weekly"
    narrative = (
        f"In your {label} report ({start_date} to {end_date}), you recorded "
        f"{len(visits)} confirmed visit{'s' if len(visits) != 1 else ''} "
        f"({breakdown['maternal_health']} maternal health, {breakdown['child_health']} child health, "
        f"{breakdown['immunisation']} immunisation, {breakdown['general_followup']} general follow-up), "
        f"completed {len(completed_in_period)} follow-up{'s' if len(completed_in_period) != 1 else ''}, "
        f"and have {len(pending_items)} pending follow-up{'s' if len(pending_items) != 1 else ''} "
        f"({len(overdue_items)} overdue)."
    )

    return WorkReportOut(
        period="daily" if period == "daily" else "weekly",
        start_date=start_date,
        end_date=end_date,
        total_visits=len(visits),
        completed_followups=len(completed_in_period),
        pending_followups=len(pending_items),
        overdue_followups=len(overdue_items),
        category_breakdown=breakdown,
        narrative_summary=narrative,
        visits=visits,
        pending_items=pending_items,
    )


def list_visits_records(
    conn: sqlite3.Connection,
    beneficiary_id: Optional[str] = None,
    visit_date: Optional[str] = None,
    limit: int = 100,
) -> List[VisitOut]:
    clauses: List[str] = []
    params: List[Any] = []
    if beneficiary_id:
        clauses.append("beneficiary_id = ?")
        params.append(beneficiary_id)
    if visit_date:
        clauses.append("visit_date = ?")
        params.append(visit_date)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    rows = conn.execute(
        f"SELECT * FROM visits {where} ORDER BY visit_date DESC, id DESC LIMIT ?",
        params,
    ).fetchall()
    return [_row_to_visit(r) for r in rows]


def list_followups_records(
    conn: sqlite3.Connection,
    bucket: Optional[str] = None,
    reference_date: Optional[date] = None,
) -> List[FollowUpOut]:
    today = reference_date or date.today()
    rows = conn.execute(
        "SELECT * FROM follow_ups ORDER BY status ASC, due_date ASC, id DESC"
    ).fetchall()
    items = [_row_to_followup(r, today) for r in rows]
    if bucket and bucket != "all":
        items = [item for item in items if item.bucket == bucket]
    return items


def complete_followup_record(
    conn: sqlite3.Connection,
    followup_id: int,
    reference_date: Optional[date] = None,
) -> Optional[FollowUpOut]:
    today = reference_date or date.today()
    row = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (followup_id,)).fetchone()
    if row is None:
        return None
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "UPDATE follow_ups SET status = 'completed', completed_at = ? WHERE id = ?",
        (now_iso, followup_id),
    )
    refresh_beneficiary_next_followup(conn, row["beneficiary_id"])
    conn.commit()
    updated = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (followup_id,)).fetchone()
    return _row_to_followup(updated, today)


def reschedule_followup_record(
    conn: sqlite3.Connection,
    followup_id: int,
    new_due_date: str,
    reference_date: Optional[date] = None,
) -> Optional[FollowUpOut]:
    today = reference_date or date.today()
    row = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (followup_id,)).fetchone()
    if row is None:
        return None
    conn.execute(
        "UPDATE follow_ups SET due_date = ?, status = 'pending', completed_at = NULL WHERE id = ?",
        (new_due_date, followup_id),
    )
    refresh_beneficiary_next_followup(conn, row["beneficiary_id"])
    conn.commit()
    updated = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (followup_id,)).fetchone()
    return _row_to_followup(updated, today)


def get_dashboard_stats(
    conn: sqlite3.Connection,
    reference_date: Optional[date] = None,
) -> DashboardStatsOut:
    today = reference_date or date.today()
    today_str = today.isoformat()

    total_beneficiaries = conn.execute("SELECT COUNT(*) FROM beneficiaries").fetchone()[0]
    visits_today = conn.execute(
        "SELECT COUNT(*) FROM visits WHERE visit_date = ?", (today_str,)
    ).fetchone()[0]

    followups = list_followups_records(conn, reference_date=today)
    pending = [f for f in followups if f.status == "pending"]
    upcoming = [f for f in pending if f.bucket == "upcoming"]
    due_today = [f for f in pending if f.bucket == "due_today"]
    overdue = [f for f in pending if f.bucket == "overdue"]

    return DashboardStatsOut(
        total_beneficiaries=total_beneficiaries,
        visits_today=visits_today,
        upcoming_follow_ups=len(upcoming),
        pending_follow_ups=len(pending),
        due_today_follow_ups=len(due_today),
        overdue_follow_ups=len(overdue),
        today_date=today_str,
    )


REGIONAL_QUERY_TEMPLATES: Dict[str, Dict[str, str]] = {
    "hi-IN": {
        "week_none": "अगले सात दिनों के लिए कोई फ़ॉलो-अप निर्धारित नहीं है।",
        "week_some": "इस सप्ताह आपके {count} फ़ॉलो-अप हैं: {details}।",
        "today_none": "आज अभी तक कोई विज़िट दर्ज नहीं हुई है।",
        "today_some": "आज आपने {count} विज़िट दर्ज किए हैं: {names}।",
        "ben_ask": "आप किस लाभार्थी की जानकारी देखना चाहती हैं?",
        "ben_missing": "आपके रिकॉर्ड में {name} नाम का कोई लाभार्थी नहीं मिला।",
        "ben_summary": "{name} ({category}) — गाँव: {village}{preg}{next_fup}।",
        "recent_none": "अभी तक कोई विज़िट दर्ज नहीं है।",
        "recent_some": "आपके हाल के {count} विज़िट: {summaries}।",
        "pending_none": "कोई बकाया फ़ॉलो-अप रिमाइंडर नहीं है।",
        "pending_some": "आपके {count} बकाया रिमाइंडर हैं: {entries}।",
    },
    "kn-IN": {
        "week_none": "ಮುಂದಿನ ಏಳು ದಿನಗಳಲ್ಲಿ ಯಾವುದೇ ಫಾಲೋ-ಅಪ್ ನಿಗದಿಯಾಗಿಲ್ಲ.",
        "week_some": "ಈ ವಾರ ನಿಮಗೆ {count} ಫಾಲೋ-ಅಪ್‌ಗಳಿವೆ: {details}.",
        "today_none": "ಇಂದು ಇನ್ನೂ ಯಾವುದೇ ಭೇಟಿ ದಾಖಲಾಗಿಲ್ಲ.",
        "today_some": "ಇಂದು ನೀವು {count} ಭೇಟಿಗಳನ್ನು ದಾಖಲಿಸಿದ್ದೀರಿ: {names}.",
        "ben_ask": "ನೀವು ಯಾವ ಫಲಾನುಭವಿಯ ವಿವರಗಳನ್ನು ನೋಡಲು ಬಯಸುತ್ತೀರಿ?",
        "ben_missing": "ನಿಮ್ಮ ದಾಖಲೆಗಳಲ್ಲಿ {name} ಎಂಬ ಫಲಾನುಭವಿ ಕಂಡುಬಂದಿಲ್ಲ.",
        "ben_summary": "{name} ({category}) — ಗ್ರಾಮ: {village}{preg}{next_fup}.",
        "recent_none": "ಇನ್ನೂ ಯಾವುದೇ ಭೇಟಿ ದಾಖಲಾಗಿಲ್ಲ.",
        "recent_some": "ನಿಮ್ಮ ಇತ್ತೀಚಿನ {count} ಭೇಟಿಗಳು: {summaries}.",
        "pending_none": "ಯಾವುದೇ ಬಾಕಿ ಫಾಲೋ-ಅಪ್ ರಿಮೈಂಡರ್‌ಗಳಿಲ್ಲ.",
        "pending_some": "ನಿಮಗೆ {count} ಬಾಕಿ ರಿಮೈಂಡರ್‌ಗಳಿವೆ: {entries}.",
    },
    "ta-IN": {
        "week_none": "அடுத்த ஏழு நாட்களில் பின்தொடர்தல் எதுவும் இல்லை.",
        "week_some": "இந்த வாரம் {count} பின்தொடர்தல்கள் உள்ளன: {details}.",
        "today_none": "இன்று இதுவரை எந்த வருகையும் பதிவு செய்யப்படவில்லை.",
        "today_some": "இன்று {count} வருகைகள் பதிவு செய்யப்பட்டுள்ளன: {names}.",
        "ben_ask": "எந்தப் பயனாளியின் விவரங்களைப் பார்க்க விரும்புகிறீர்கள்?",
        "ben_missing": "{name} என்ற பயனாளி உங்கள் பதிவுகளில் இல்லை.",
        "ben_summary": "{name} ({category}) — கிராமம்: {village}{preg}{next_fup}.",
        "recent_none": "இதுவரை வருகைகள் எதுவும் பதிவு செய்யப்படவில்லை.",
        "recent_some": "உங்கள் சமீபத்திய {count} வருகைகள்: {summaries}.",
        "pending_none": "நிலுவையில் உள்ள நினைவூட்டல்கள் எதுவும் இல்லை.",
        "pending_some": "{count} நிலுவை நினைவூட்டல்கள் உள்ளன: {entries}.",
    },
    "te-IN": {
        "week_none": "రాబోయే ఏడు రోజుల్లో ఫాలో-అప్‌లు ఏవీ లేవు.",
        "week_some": "ఈ వారం మీకు {count} ఫాలో-అప్‌లు ఉన్నాయి: {details}.",
        "today_none": "ఈరోజు ఇంకా సందర్శనలు ఏవీ నమోదు కాలేదు.",
        "today_some": "ఈరోజు మీరు {count} సందర్శనలు నమోదు చేశారు: {names}.",
        "ben_ask": "ఏ లబ్ధిదారుని వివరాలు చూడాలనుకుంటున్నారు?",
        "ben_missing": "మీ రికార్డులలో {name} పేరుతో లబ్ధిదారు కనిపించలేదు.",
        "ben_summary": "{name} ({category}) — గ్రామం: {village}{preg}{next_fup}.",
        "recent_none": "ఇంకా సందర్శనలు ఏవీ నమోదు కాలేదు.",
        "recent_some": "మీ ఇటీవలి {count} సందర్శనలు: {summaries}.",
        "pending_none": "పెండింగ్ ఫాలో-అప్ రిమైండర్లు ఏవీ లేవు.",
        "pending_some": "మీకు {count} పెండింగ్ రిమైండర్లు ఉన్నాయి: {entries}.",
    },
    "ml-IN": {
        "week_none": "അടുത്ത ഏഴ് ദിവസങ്ങളിൽ ഫോളോ-അപ്പുകൾ ഒന്നുമില്ല.",
        "week_some": "ഈ ആഴ്ച {count} ഫോളോ-അപ്പുകൾ ഉണ്ട്: {details}.",
        "today_none": "ഇന്ന് ഇതുവരെ സന്ദർശനങ്ങളൊന്നും രേഖപ്പെടുത്തിയിട്ടില്ല.",
        "today_some": "ഇന്ന് {count} സന്ദർശനങ്ങൾ രേഖപ്പെടുത്തി: {names}.",
        "ben_ask": "ഏത് ഗുണഭോക്താവിന്റെ വിവരങ്ങളാണ് കാണേണ്ടത്?",
        "ben_missing": "നിങ്ങളുടെ രേഖകളിൽ {name} എന്ന ഗുണഭോക്താവിനെ കണ്ടെത്തിയില്ല.",
        "ben_summary": "{name} ({category}) — ഗ്രാമം: {village}{preg}{next_fup}.",
        "recent_none": "ഇതുവരെ സന്ദർശനങ്ങളൊന്നും രേഖപ്പെടുത്തിയിട്ടില്ല.",
        "recent_some": "ഏറ്റവും പുതിയ {count} സന്ദർശനങ്ങൾ: {summaries}.",
        "pending_none": "ബാക്കിയുള്ള റിമൈൻഡറുകൾ ഒന്നുമില്ല.",
        "pending_some": "{count} റിമൈൻഡറുകൾ ബാക്കിയുണ്ട്: {entries}.",
    },
    "mr-IN": {
        "week_none": "पुढील सात दिवसांत कोणताही फॉलो-अप नाही.",
        "week_some": "या आठवड्यात {count} फॉलो-अप आहेत: {details}.",
        "today_none": "आज अद्याप कोणतीही भेट नोंदवलेली नाही.",
        "today_some": "आज तुम्ही {count} भेटी नोंदवल्या आहेत: {names}.",
        "ben_ask": "तुम्हाला कोणत्या लाभार्थ्याची माहिती पहायची आहे?",
        "ben_missing": "तुमच्या नोंदींमध्ये {name} नावाचा लाभार्थी सापडला नाही.",
        "ben_summary": "{name} ({category}) — गाव: {village}{preg}{next_fup}.",
        "recent_none": "अद्याप कोणत्याही भेटी नोंदवलेल्या नाहीत.",
        "recent_some": "तुमच्या अलीकडील {count} भेटी: {summaries}.",
        "pending_none": "कोणतेही प्रलंबित फॉलो-अप नाहीत.",
        "pending_some": "तुमचे {count} प्रलंबित रिमाइंडर आहेत: {entries}.",
    },
    "gu-IN": {
        "week_none": "આગામી સાત દિવસ માટે કોઈ ફોલો-અપ નથી.",
        "week_some": "આ અઠવાડિયે {count} ફોલો-અપ છે: {details}.",
        "today_none": "આજે હજી સુધી કોઈ મુલાકાત નોંધાઈ નથી.",
        "today_some": "આજે તમે {count} મુલાકાતો નોંધી છે: {names}.",
        "ben_ask": "તમે કયા લાભાર્થીની વિગતો જોવા માંગો છો?",
        "ben_missing": "તમારા રેકોર્ડમાં {name} નામના કોઈ લાભાર્થી મળ્યા નથી.",
        "ben_summary": "{name} ({category}) — ગામ: {village}{preg}{next_fup}.",
        "recent_none": "હજી સુધી કોઈ મુલાકાત નોંધાઈ નથી.",
        "recent_some": "તમારી તાજેતરની {count} મુલાકાતો: {summaries}.",
        "pending_none": "કોઈ બાકી ફોલો-અપ રિમાઇન્ડર નથી.",
        "pending_some": "તમારા {count} બાકી રિમાઇન્ડર છે: {entries}.",
    },
    "bn-IN": {
        "week_none": "আগামী সাত দিনের মধ্যে কোনো ফলো-আপ নির্ধারিত নেই।",
        "week_some": "এই সপ্তাহে আপনার {count}টি ফলো-আপ আছে: {details}।",
        "today_none": "আজ এখনো কোনো ভিজিট নথিভুক্ত হয়নি।",
        "today_some": "আজ আপনি {count}টি ভিজিট নথিভুক্ত করেছেন: {names}।",
        "ben_ask": "আপনি কোন উপভোক্তার বিবরণ দেখতে চান?",
        "ben_missing": "আপনার রেকর্ডে {name} নামের কোনো উপভোক্তা পাওয়া যায়নি।",
        "ben_summary": "{name} ({category}) — গ্রাম: {village}{preg}{next_fup}।",
        "recent_none": "এখনো কোনো ভিজিট নথিভুক্ত হয়নি।",
        "recent_some": "আপনার সাম্প্রতিক {count}টি ভিজিট: {summaries}।",
        "pending_none": "কোনো বাকি ফলো-আপ রিমাইন্ডার নেই।",
        "pending_some": "আপনার {count}টি বাকি রিমাইন্ডার আছে: {entries}।",
    },
    "pa-IN": {
        "week_none": "ਅਗਲੇ ਸੱਤ ਦਿਨਾਂ ਲਈ ਕੋਈ ਫਾਲੋ-ਅੱਪ ਨਹੀਂ ਹੈ।",
        "week_some": "ਇਸ ਹਫ਼ਤੇ ਤੁਹਾਡੇ {count} ਫਾਲੋ-ਅੱਪ ਹਨ: {details}।",
        "today_none": "ਅੱਜ ਹਾਲੇ ਤੱਕ ਕੋਈ ਵਿਜ਼ਿਟ ਦਰਜ ਨਹੀਂ ਹੋਇਆ।",
        "today_some": "ਅੱਜ ਤੁਸੀਂ {count} ਵਿਜ਼ਿਟ ਦਰਜ ਕੀਤੇ ਹਨ: {names}।",
        "ben_ask": "ਤੁਸੀਂ ਕਿਸ ਲਾਭਪਾਤਰੀ ਦੇ ਵੇਰਵੇ ਦੇਖਣਾ ਚਾਹੁੰਦੇ ਹੋ?",
        "ben_missing": "ਤੁਹਾਡੇ ਰਿਕਾਰਡ ਵਿੱਚ {name} ਨਾਮ ਦਾ ਕੋਈ ਲਾਭਪਾਤਰੀ ਨਹੀਂ ਮਿਲਿਆ।",
        "ben_summary": "{name} ({category}) — ਪਿੰਡ: {village}{preg}{next_fup}।",
        "recent_none": "ਹਾਲੇ ਤੱਕ ਕੋਈ ਵਿਜ਼ਿਟ ਦਰਜ ਨਹੀਂ ਹੋਇਆ।",
        "recent_some": "ਤੁਹਾਡੇ ਹਾਲੀਆ {count} ਵਿਜ਼ਿਟ: {summaries}।",
        "pending_none": "ਕੋਈ ਬਕਾਇਆ ਰੀਮਾਈਂਡਰ ਨਹੀਂ ਹੈ।",
        "pending_some": "ਤੁਹਾਡੇ {count} ਬਕਾਇਆ ਰੀਮਾਈਂਡਰ ਹਨ: {entries}।",
    },
    "or-IN": {
        "week_none": "ଆସନ୍ତା ସାତ ଦିନ ପାଇଁ କୌଣସି ଫଲୋ-ଅପ୍ ନାହିଁ।",
        "week_some": "ଏହି ସପ୍ତାହରେ {count}ଟି ଫଲୋ-ଅପ୍ ଅଛି: {details}।",
        "today_none": "ଆଜି ଏପର୍ଯ୍ୟନ୍ତ କୌଣସି ପରିଦର୍ଶନ ଲେଖାଯାଇ ନାହିଁ।",
        "today_some": "ଆଜି ଆପଣ {count}ଟି ପରିଦର୍ଶନ ଲେଖିଛନ୍ତି: {names}।",
        "ben_ask": "ଆପଣ କେଉଁ ହିତାଧିକାରୀଙ୍କ ବିବରଣୀ ଦେଖିବାକୁ ଚାହୁଁଛନ୍ତି?",
        "ben_missing": "ଆପଣଙ୍କ ରେକର୍ଡରେ {name} ନାମକ ହିତାଧିକାରୀ ମିଳିଲେ ନାହିଁ।",
        "ben_summary": "{name} ({category}) — ଗ୍ରାମ: {village}{preg}{next_fup}।",
        "recent_none": "ଏପର୍ଯ୍ୟନ୍ତ କୌଣସି ପରିଦର୍ଶନ ଲେଖାଯାଇ ନାହିଁ।",
        "recent_some": "ଆପଣଙ୍କର ସାମ୍ପ୍ରତିକ {count}ଟି ପରିଦର୍ଶନ: {summaries}।",
        "pending_none": "କୌଣସି ବାକି ରିମାଇଣ୍ଡର ନାହିଁ।",
        "pending_some": "ଆପଣଙ୍କର {count}ଟି ବାକି ରିମাইଣ୍ଡର ଅଛି: {entries}।",
    },
    "as-IN": {
        "week_none": "অহা সাত দিনৰ বাবে কোনো ফলো-আপ নিৰ্ধাৰিত নাই।",
        "week_some": "এই সপ্তাহত আপোনাৰ {count}টা ফলো-আপ আছে: {details}।",
        "today_none": "আজি এতিয়ালৈকে কোনো পৰিদৰ্শন নথিভুক্ত হোৱা নাই।",
        "today_some": "আজি আপুনি {count}টা পৰিদৰ্শন নথিভুক্ত কৰিছে: {names}।",
        "ben_ask": "আপুনি কোন হিতাধিকাৰীৰ বিৱৰণ চাব বিচাৰে?",
        "ben_missing": "আপোনাৰ ৰেকৰ্ডত {name} নামৰ কোনো হিতাধিকাৰী পোৱা নগ'ল।",
        "ben_summary": "{name} ({category}) — গাঁও: {village}{preg}{next_fup}।",
        "recent_none": "এতিয়ালৈকে কোনো পৰিদৰ্শন নথিভুক্ত হোৱা নাই।",
        "recent_some": "আপোনাৰ শেহতীয়া {count}টা পৰিদৰ্শন: {summaries}।",
        "pending_none": "কোনো বাকী থকা ৰিমাইণ্ডাৰ নাই।",
        "pending_some": "আপোনাৰ {count}টা বাকী ৰিমাইণ্ডাৰ আছে: {entries}।",
    },
    "ur-IN": {
        "week_none": "اگلے سات دنوں کے لیے کوئی فالو اپ مقرر نہیں ہے۔",
        "week_some": "اس ہفتے آپ کے {count} فالو اپ ہیں: {details}۔",
        "today_none": "آج ابھی تک کوئی وزٹ درج نہیں ہوا ہے۔",
        "today_some": "آج آپ نے {count} وزٹ درج کیے ہیں: {names}۔",
        "ben_ask": "آپ کس مستفید فرد کی تفصیلات دیکھنا چاہتی ہیں؟",
        "ben_missing": "آپ کے ریکارڈ میں {name} نام کا کوئی فرد نہیں ملا۔",
        "ben_summary": "{name} ({category}) — گاؤں: {village}{preg}{next_fup}۔",
        "recent_none": "ابھی تک کوئی وزٹ درج نہیں ہوا ہے۔",
        "recent_some": "آپ کے حالیہ {count} وزٹ: {summaries}۔",
        "pending_none": "کوئی بقایا فالو اپ ریمائنڈر نہیں ہے۔",
        "pending_some": "آپ کے {count} بقایا ریمائنڈر ہیں: {entries}۔",
    },
}


def execute_voice_query(
    conn: sqlite3.Connection,
    intent: str,
    target_name: Optional[str] = None,
    language: str = "en-IN",
    reference_date: Optional[date] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Run real SQLite database queries for voice commands and generate spoken response."""
    today = reference_date or date.today()
    today_str = today.isoformat()
    week_end_str = (today + timedelta(days=7)).isoformat()
    tpl = REGIONAL_QUERY_TEMPLATES.get(language)

    if intent == "query_followups_week":
        followups = list_followups_records(conn, reference_date=today)
        week_items = [
            f for f in followups
            if f.status == "pending" and today_str <= f.due_date <= week_end_str
        ]
        if not week_items:
            spoken = (
                tpl["week_none"]
                if tpl
                else "You have no follow-ups scheduled for the next seven days."
            )
        else:
            details = [f"{item.beneficiary_name} ({item.due_date})" for item in week_items[:6]]
            details_str = ", ".join(details)
            spoken = (
                tpl["week_some"].format(count=len(week_items), details=details_str)
                if tpl
                else f"You have {len(week_items)} follow-up{'s' if len(week_items) != 1 else ''} this week: "
                + ", ".join(f"{item.beneficiary_name} on {item.due_date}" for item in week_items[:6])
                + "."
            )
        return spoken, {
            "type": "followups_week",
            "items": [item.model_dump() for item in week_items],
        }

    if intent == "query_today_summary":
        visits = list_visits_records(conn, visit_date=today_str, limit=50)
        if not visits:
            spoken = tpl["today_none"] if tpl else "No visits have been recorded today yet."
        else:
            names = ", ".join(v.beneficiary_name for v in visits[:6])
            spoken = (
                tpl["today_some"].format(count=len(visits), names=names)
                if tpl
                else f"You have recorded {len(visits)} visit{'s' if len(visits) != 1 else ''} today, for {names}."
            )
        return spoken, {
            "type": "today_summary",
            "count": len(visits),
            "date": today_str,
            "visits": [v.model_dump() for v in visits],
        }

    if intent == "query_beneficiary":
        if not target_name:
            return (
                tpl["ben_ask"] if tpl else "Which beneficiary's details would you like to view?",
                {"type": "beneficiary_detail", "beneficiary": None},
            )
        row = conn.execute(
            "SELECT id FROM beneficiaries WHERE LOWER(name) LIKE LOWER(?) ORDER BY name ASC LIMIT 1",
            (f"%{target_name.strip()}%",),
        ).fetchone()
        if row is None:
            return (
                tpl["ben_missing"].format(name=target_name)
                if tpl
                else f"I could not find a beneficiary named {target_name} in your records.",
                {"type": "beneficiary_detail", "beneficiary": None, "searched_name": target_name},
            )
        detail = get_beneficiary_detail_record(conn, row["id"], reference_date=today)
        assert detail is not None
        if tpl:
            preg = f", {detail.pregnancy_months} months" if detail.pregnancy_months else ""
            next_fup = f", follow-up: {detail.next_follow_up_date}" if detail.next_follow_up_date else ""
            spoken = tpl["ben_summary"].format(
                name=detail.name,
                category=detail.category.replace("_", " "),
                village=detail.village or "Field Area",
                preg=preg,
                next_fup=next_fup,
            )
        else:
            parts = [f"{detail.name} is registered under {detail.category.replace('_', ' ')}"]
            if detail.village:
                parts.append(f"in {detail.village}")
            if detail.pregnancy_months:
                parts.append(f"and is {detail.pregnancy_months} months pregnant")
            if detail.next_follow_up_date:
                parts.append(f"with next follow-up on {detail.next_follow_up_date}")
            spoken = " ".join(parts) + "."
        return spoken, {
            "type": "beneficiary_detail",
            "beneficiary": detail.model_dump(),
        }

    if intent == "query_recent_visits":
        visits = list_visits_records(conn, limit=5)
        if not visits:
            spoken = tpl["recent_none"] if tpl else "There are no recorded visits yet."
        else:
            summaries = ", ".join(f"{v.beneficiary_name} ({v.visit_date})" for v in visits)
            spoken = (
                tpl["recent_some"].format(count=len(visits), summaries=summaries)
                if tpl
                else f"Here are your {len(visits)} most recent visits: "
                + ", ".join(f"{v.beneficiary_name} on {v.visit_date}" for v in visits)
                + "."
            )
        return spoken, {
            "type": "recent_visits",
            "visits": [v.model_dump() for v in visits],
        }

    if intent == "query_pending_reminders":
        followups = list_followups_records(conn, reference_date=today)
        pending = [f for f in followups if f.status == "pending"]
        if not pending:
            spoken = tpl["pending_none"] if tpl else "You have no pending follow-up reminders."
        else:
            entries = ", ".join(
                f"{f.beneficiary_name} ({f.bucket.replace('_', ' ')} · {f.due_date})"
                for f in pending[:6]
            )
            spoken = (
                tpl["pending_some"].format(count=len(pending), entries=entries)
                if tpl
                else f"You have {len(pending)} pending reminder{'s' if len(pending) != 1 else ''}: "
                + ", ".join(
                    f"{f.beneficiary_name} ({f.bucket.replace('_', ' ')} on {f.due_date})"
                    for f in pending[:6]
                )
                + "."
            )
        return spoken, {
            "type": "pending_reminders",
            "items": [f.model_dump() for f in pending],
        }

    if intent == "query_followups_tomorrow":
        tomorrow_str = (today + timedelta(days=1)).isoformat()
        followups = list_followups_records(conn, reference_date=today)
        tomorrow_items = [
            f for f in followups
            if f.status == "pending" and f.due_date == tomorrow_str
        ]
        if not tomorrow_items:
            spoken = f"You have no follow-ups scheduled for tomorrow ({tomorrow_str})."
        else:
            details = ", ".join(f"{item.beneficiary_name} ({item.reason})" for item in tomorrow_items[:6])
            spoken = (
                f"You have {len(tomorrow_items)} follow-up{'s' if len(tomorrow_items) != 1 else ''} "
                f"scheduled for tomorrow ({tomorrow_str}): {details}."
            )
        return spoken, {
            "type": "followups_week",
            "items": [item.model_dump() for item in tomorrow_items],
        }

    if intent == "query_beneficiaries_village":
        village = (target_name or "").strip()
        bens = list_beneficiaries_records(conn, search=village)
        matching = [b for b in bens if village.lower() in b.village.lower()] if village else bens
        if not matching:
            spoken = f"No beneficiaries found in {village}."
        else:
            names = ", ".join(b.name for b in matching[:8])
            spoken = f"Found {len(matching)} beneficiar{'ies' if len(matching) != 1 else 'y'} in {village}: {names}."
        return spoken, {
            "type": "beneficiaries_list",
            "village": village,
            "items": [b.model_dump() for b in matching],
        }

    if intent in {"query_daily_report", "query_weekly_report"}:
        period = "daily" if intent == "query_daily_report" else "weekly"
        report = generate_work_report(conn, period=period, reference_date=today)
        return report.narrative_summary, {
            "type": "work_report",
            "report": report.model_dump(),
        }

    if intent == "voice_complete_followup":
        if not target_name:
            return (
                "Which beneficiary's follow-up reminder would you like to mark completed?",
                {"type": "complete_followup_prompt", "followup": None},
            )
        followups = list_followups_records(conn, reference_date=today)
        match = next(
            (
                f for f in followups
                if f.status == "pending" and target_name.lower() in f.beneficiary_name.lower()
            ),
            None,
        )
        if match is None:
            return (
                f"There are no pending follow-up reminders for {target_name}.",
                {"type": "complete_followup_prompt", "followup": None},
            )
        spoken = (
            f"I found a pending follow-up for {match.beneficiary_name} due on {match.due_date} "
            f"({match.reason}). Should I mark it as completed?"
        )
        return spoken, {
            "type": "complete_followup_prompt",
            "followup": match.model_dump(),
        }

    if intent == "voice_update_visit":
        if target_name:
            row = conn.execute(
                "SELECT * FROM visits WHERE LOWER(beneficiary_name) LIKE LOWER(?) ORDER BY visit_date DESC, id DESC LIMIT 1",
                (f"%{target_name.strip()}%",),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM visits ORDER BY visit_date DESC, id DESC LIMIT 1"
            ).fetchone()
        if row is None:
            return (
                "I could not find an existing visit record to update.",
                {"type": "update_visit_prompt", "existing_visit": None},
            )
        existing_visit = _row_to_visit(row)
        spoken = (
            f"I found the latest visit for {existing_visit.beneficiary_name} on {existing_visit.visit_date}. "
            f"Please confirm the changes before saving."
        )
        return spoken, {
            "type": "update_visit_prompt",
            "existing_visit": existing_visit.model_dump(),
        }

    return "I could not process that query.", {"type": "unknown"}
