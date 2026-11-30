import sqlite3
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from ..database import get_db
from ..models import FollowUpOut, FollowUpReschedule
from ..services import (
    complete_followup_record,
    list_followups_records,
    reschedule_followup_record,
)

router = APIRouter(prefix="/api/followups", tags=["followups"])


@router.get("", response_model=List[FollowUpOut])
def list_followups(
    bucket: Optional[str] = Query(
        default=None,
        pattern=r"^(all|due_today|upcoming|overdue|completed)$",
    ),
    db: sqlite3.Connection = Depends(get_db),
):
    return list_followups_records(db, bucket=bucket)


@router.post("/{followup_id}/complete", response_model=FollowUpOut)
@router.patch("/{followup_id}/complete", response_model=FollowUpOut)
def complete_followup(
    followup_id: int,
    db: sqlite3.Connection = Depends(get_db),
):
    updated = complete_followup_record(db, followup_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Follow-up reminder not found.")
    return updated


@router.post("/{followup_id}/reschedule", response_model=FollowUpOut)
@router.patch("/{followup_id}/reschedule", response_model=FollowUpOut)
def reschedule_followup(
    followup_id: int,
    payload: FollowUpReschedule,
    db: sqlite3.Connection = Depends(get_db),
):
    updated = reschedule_followup_record(db, followup_id, payload.due_date)
    if updated is None:
        raise HTTPException(status_code=404, detail="Follow-up reminder not found.")
    return updated
