import sqlite3
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..database import get_db
from ..models import BeneficiaryCreate, BeneficiaryDetailOut, BeneficiaryOut, ImmunisationOut
from ..services import (
    complete_immunisation_record,
    create_beneficiary_record,
    get_beneficiary_detail_record,
    list_beneficiaries_records,
)

router = APIRouter(prefix="/api/beneficiaries", tags=["beneficiaries"])


@router.get("", response_model=List[BeneficiaryOut])
def list_beneficiaries(
    search: Optional[str] = Query(default=None, max_length=120),
    db: sqlite3.Connection = Depends(get_db),
):
    return list_beneficiaries_records(db, search=search)


@router.post("", response_model=BeneficiaryOut, status_code=status.HTTP_201_CREATED)
def create_beneficiary(
    payload: BeneficiaryCreate,
    db: sqlite3.Connection = Depends(get_db),
):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Beneficiary name cannot be empty.")
    return create_beneficiary_record(db, payload)


@router.get("/{beneficiary_id}", response_model=BeneficiaryDetailOut)
def get_beneficiary(
    beneficiary_id: str,
    db: sqlite3.Connection = Depends(get_db),
):
    detail = get_beneficiary_detail_record(db, beneficiary_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found.")
    return detail


@router.post("/{beneficiary_id}/vaccines/{vaccine_id}/complete", response_model=ImmunisationOut)
def complete_beneficiary_vaccine(
    beneficiary_id: str,
    vaccine_id: int,
    db: sqlite3.Connection = Depends(get_db),
):
    updated = complete_immunisation_record(db, beneficiary_id, vaccine_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Immunisation record not found.")
    return updated
