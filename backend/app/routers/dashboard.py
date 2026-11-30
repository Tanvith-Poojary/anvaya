import sqlite3
from fastapi import APIRouter, Depends, Query

from ..database import get_db
from ..models import DailyBriefingOut, DashboardStatsOut
from ..services import get_daily_briefing, get_dashboard_stats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardStatsOut)
def read_dashboard(db: sqlite3.Connection = Depends(get_db)):
    return get_dashboard_stats(db)


@router.get("/briefing", response_model=DailyBriefingOut)
def read_daily_briefing(
    language: str = Query(default="en-IN"),
    db: sqlite3.Connection = Depends(get_db),
):
    return get_daily_briefing(db, language=language)
