import csv
import io
import sqlite3
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import JSONResponse

from ..database import get_db
from ..models import (
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    VisitCreate,
    VisitOut,
    VisitUpdate,
)
from ..services import (
    DuplicateVisitError,
    create_confirmed_visit_record,
    find_duplicate_visits,
    list_visits_records,
    update_confirmed_visit_record,
)

router = APIRouter(prefix="/api/visits", tags=["visits"])


@router.get("/export")
def export_visits_register_csv(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        """
        SELECT
            v.id,
            v.visit_date,
            v.beneficiary_id,
            v.beneficiary_name,
            COALESCE(b.village, '') AS village,
            b.age AS age,
            v.visit_category,
            v.pregnancy_months,
            v.blood_pressure,
            v.ifa_tablets,
            v.danger_signs,
            v.risk_level,
            v.follow_up_date,
            v.confirmation_status,
            v.language,
            v.notes
        FROM visits v
        LEFT JOIN beneficiaries b ON b.id = v.beneficiary_id
        ORDER BY v.visit_date DESC, v.id DESC
        """
    ).fetchall()

    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM so Excel renders Indian regional scripts cleanly
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Sl. No.",
            "Visit Date",
            "Beneficiary ID",
            "Beneficiary Name",
            "Village / Area",
            "Age",
            "Category",
            "Pregnancy (Months)",
            "Blood Pressure",
            "IFA Tablets",
            "Danger Signs",
            "Risk Level",
            "Follow-up Date",
            "Confirmation Status",
            "Language",
            "Notes",
        ]
    )
    for idx, r in enumerate(rows, start=1):
        writer.writerow(
            [
                idx,
                r["visit_date"],
                r["beneficiary_id"],
                r["beneficiary_name"],
                r["village"],
                r["age"] if r["age"] is not None else "",
                r["visit_category"].replace("_", " ").title(),
                r["pregnancy_months"] if r["pregnancy_months"] is not None else "",
                r["blood_pressure"] or "",
                r["ifa_tablets"] if r["ifa_tablets"] is not None else "",
                r["danger_signs"] or "",
                (r["risk_level"] or "normal").title(),
                r["follow_up_date"] or "",
                r["confirmation_status"].title(),
                r["language"],
                r["notes"],
            ]
        )

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="anvaya-asha-register.csv"'
        },
    )


@router.get("", response_model=List[VisitOut])
def list_visits(
    beneficiary_id: Optional[str] = Query(default=None),
    visit_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    limit: int = Query(default=100, ge=1, le=500),
    db: sqlite3.Connection = Depends(get_db),
):
    return list_visits_records(
        db, beneficiary_id=beneficiary_id, visit_date=visit_date, limit=limit
    )


@router.post("/check-duplicate", response_model=DuplicateCheckResponse)
def check_duplicate_visit(
    payload: DuplicateCheckRequest,
    db: sqlite3.Connection = Depends(get_db),
):
    matches = find_duplicate_visits(
        db,
        beneficiary_id=payload.beneficiary_id,
        beneficiary_name=payload.beneficiary_name,
        visit_date=payload.visit_date,
    )
    if matches:
        return DuplicateCheckResponse(
            has_duplicate=True,
            message="A similar visit record already exists. Would you like to review it?",
            matching_visits=matches,
        )
    return DuplicateCheckResponse(has_duplicate=False, message="", matching_visits=[])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_visit(
    payload: VisitCreate,
    db: sqlite3.Connection = Depends(get_db),
):
    try:
        visit, follow_up, created_new_beneficiary = create_confirmed_visit_record(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DuplicateVisitError as exc:
        return JSONResponse(
            status_code=409,
            content={
                "detail": str(exc),
                "duplicate_detected": True,
                "matching_visits": [v.model_dump() for v in exc.matching_visits],
            },
        )
    except LookupError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return {
        "visit": visit,
        "follow_up": follow_up,
        "created_new_beneficiary": created_new_beneficiary,
    }


@router.patch("/{visit_id}", response_model=VisitOut)
def update_visit(
    visit_id: int,
    payload: VisitUpdate,
    db: sqlite3.Connection = Depends(get_db),
):
    try:
        updated = update_confirmed_visit_record(db, visit_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Visit record not found.")
    return updated
