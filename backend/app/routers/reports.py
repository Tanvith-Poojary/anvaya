import sqlite3
from fastapi import APIRouter, Depends, Query

from ..database import get_db
from ..models import WorkReportOut
from ..services import generate_work_report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/summary", response_model=WorkReportOut)
def get_work_report_summary(
    period: str = Query(default="weekly", pattern=r"^(daily|weekly)$"),
    db: sqlite3.Connection = Depends(get_db),
):
    return generate_work_report(db, period=period)
