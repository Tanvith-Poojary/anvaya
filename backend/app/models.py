from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


BeneficiaryCategory = Literal[
    "maternal_health",
    "child_health",
    "immunisation",
    "general_followup",
]

SupportedLanguage = Literal[
    "en-IN",
    "hi-IN",
    "kn-IN",
    "ta-IN",
    "te-IN",
    "ml-IN",
    "mr-IN",
    "gu-IN",
    "bn-IN",
    "pa-IN",
    "or-IN",
    "as-IN",
    "ur-IN",
]


class BeneficiaryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    village: str = Field(default="", max_length=120)
    category: BeneficiaryCategory = "general_followup"
    pregnancy_months: Optional[int] = Field(default=None, ge=1, le=10)
    notes: str = Field(default="", max_length=1000)
    next_follow_up_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class BeneficiaryOut(BaseModel):
    id: str
    name: str
    age: Optional[int] = None
    village: str
    category: str
    pregnancy_months: Optional[int] = None
    notes: str
    next_follow_up_date: Optional[str] = None
    created_at: str


class VisitCreate(BaseModel):
    beneficiary_id: Optional[str] = None
    beneficiary_name: str = Field(..., min_length=1, max_length=120)
    visit_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    visit_category: BeneficiaryCategory = "general_followup"
    pregnancy_months: Optional[int] = Field(default=None, ge=1, le=10)
    blood_pressure: Optional[str] = Field(default=None, max_length=32)
    ifa_tablets: Optional[int] = Field(default=None, ge=0, le=500)
    danger_signs: str = Field(default="", max_length=400)
    risk_level: Literal["normal", "attention", "high"] = "normal"
    notes: str = Field(default="", max_length=1000)
    follow_up_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    follow_up_reason: Optional[str] = Field(default=None, max_length=300)
    confirmed: bool = Field(
        ...,
        description="Explicit worker confirmation is required before saving any visit record.",
    )
    allow_duplicate: bool = False
    create_new_beneficiary: bool = False
    new_beneficiary_village: str = Field(default="", max_length=120)
    new_beneficiary_age: Optional[int] = Field(default=None, ge=0, le=120)
    raw_transcript: str = Field(default="", max_length=2000)
    language: str = Field(default="en-IN", max_length=20)


class VisitOut(BaseModel):
    id: int
    beneficiary_id: str
    beneficiary_name: str
    visit_date: str
    visit_category: str
    pregnancy_months: Optional[int] = None
    blood_pressure: Optional[str] = None
    ifa_tablets: Optional[int] = None
    danger_signs: str = ""
    risk_level: str = "normal"
    notes: str
    follow_up_date: Optional[str] = None
    confirmation_status: str
    raw_transcript: str
    language: str
    created_at: str


class ImmunisationOut(BaseModel):
    id: int
    beneficiary_id: str
    vaccine_name: str
    recommended_age: str
    status: Literal["completed", "due", "upcoming"]
    administered_date: Optional[str] = None
    due_date: Optional[str] = None
    notes: str
    created_at: str


class FollowUpOut(BaseModel):
    id: int
    beneficiary_id: str
    beneficiary_name: str
    visit_id: Optional[int] = None
    due_date: str
    reason: str
    category: str
    status: str
    bucket: Literal["due_today", "upcoming", "overdue", "completed"]
    completed_at: Optional[str] = None
    created_at: str


class FollowUpReschedule(BaseModel):
    due_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


class BeneficiaryDetailOut(BeneficiaryOut):
    visits: List[VisitOut] = []
    follow_ups: List[FollowUpOut] = []
    immunisations: List[ImmunisationOut] = []


class DashboardStatsOut(BaseModel):
    total_beneficiaries: int
    visits_today: int
    upcoming_follow_ups: int
    pending_follow_ups: int
    due_today_follow_ups: int
    overdue_follow_ups: int
    today_date: str


class VoiceParseRequest(BaseModel):
    transcript: str = Field(..., max_length=2000)
    language: SupportedLanguage = "en-IN"
    recognition_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    awaiting_confirmation: bool = False


class ParsedVisitDraft(BaseModel):
    beneficiary_id: Optional[str] = None
    beneficiary_name: Optional[str] = None
    beneficiary_exists: bool = False
    visit_date: Optional[str] = None
    visit_date_label: Optional[str] = None
    visit_category: BeneficiaryCategory = "general_followup"
    pregnancy_months: Optional[int] = None
    blood_pressure: Optional[str] = None
    ifa_tablets: Optional[int] = None
    danger_signs: str = ""
    risk_level: Literal["normal", "attention", "high"] = "normal"
    follow_up_date: Optional[str] = None
    follow_up_label: Optional[str] = None
    notes: str = ""


class VoiceParseResponse(BaseModel):
    intent: str
    transcript: str
    language: str
    confidence_warning: bool = False
    mixed_language_detected: bool = False
    clarification_needed: bool = False
    missing_fields: List[str] = []
    clarification_prompt: Optional[str] = None
    confirmation_required: bool = False
    spoken_reply: str
    visit_draft: Optional[ParsedVisitDraft] = None
    query_result: Optional[Dict[str, Any]] = None
    guidance_examples: List[str] = []


class VisitUpdate(BaseModel):
    confirmed: bool = Field(..., description="Explicit confirmation required to update a saved visit.")
    visit_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    visit_category: Optional[BeneficiaryCategory] = None
    pregnancy_months: Optional[int] = Field(default=None, ge=1, le=10)
    blood_pressure: Optional[str] = Field(default=None, max_length=32)
    ifa_tablets: Optional[int] = Field(default=None, ge=0, le=500)
    danger_signs: Optional[str] = Field(default=None, max_length=400)
    risk_level: Optional[Literal["normal", "attention", "high"]] = None
    notes: Optional[str] = Field(default=None, max_length=1000)
    follow_up_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class DuplicateCheckRequest(BaseModel):
    beneficiary_id: Optional[str] = None
    beneficiary_name: str = Field(..., min_length=1, max_length=120)
    visit_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    visit_category: Optional[BeneficiaryCategory] = None


class DuplicateCheckResponse(BaseModel):
    has_duplicate: bool
    message: str = ""
    matching_visits: List[VisitOut] = []


class DailyBriefingOut(BaseModel):
    greeting: str
    today_date: str
    planned_today_count: int
    pending_followups_count: int
    overdue_count: int
    recently_completed_count: int
    spoken_briefing: str
    planned_today: List[FollowUpOut] = []
    overdue_reminders: List[FollowUpOut] = []
    recently_completed: List[VisitOut] = []


class WorkReportOut(BaseModel):
    period: Literal["daily", "weekly"]
    start_date: str
    end_date: str
    total_visits: int
    completed_followups: int
    pending_followups: int
    overdue_followups: int
    category_breakdown: Dict[str, int]
    narrative_summary: str
    visits: List[VisitOut] = []
    pending_items: List[FollowUpOut] = []
