from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class FamilyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    family_code: str
    village_name: str
    head_of_family: str
    assigned_student_id: int
    faculty_mentor_id: int
    total_members: int
    monthly_income_inr: int
    housing_type: str
    water_source: str
    sanitation_type: str
    risk_level: str
    created_at: datetime


class FamilyCreate(BaseModel):
    family_code: str = Field(min_length=3, max_length=30)
    village_name: str = Field(min_length=2, max_length=120)
    head_of_family: str = Field(min_length=2, max_length=120)
    assigned_student_id: int
    faculty_mentor_id: int
    total_members: int = Field(default=3, ge=1, le=20)
    monthly_income_inr: int = Field(default=0, ge=0)
    housing_type: str = Field(default="Pucca", max_length=60)
    water_source: str = Field(default="Borewell", max_length=60)
    sanitation_type: str = Field(default="Toilet", max_length=60)
    risk_level: str = Field(default="low", pattern="^(low|moderate|high)$")


class VisitCreate(BaseModel):
    family_id: int
    visit_number: int = Field(default=1, ge=1, le=99)
    visit_date: date
    raw_notes: str = Field(default="", max_length=20000)
    vitals_json: dict = Field(default_factory=dict)
    client_uuid: str | None = Field(default=None, max_length=64)


class VisitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    family_id: int
    student_id: int
    visit_number: int
    visit_date: date
    raw_notes: str
    vitals_json: dict
    computed_metrics_json: dict
    status: str
    faculty_remarks: str | None
    client_uuid: str | None
    created_at: datetime
    updated_at: datetime


class SyncVisitsRequest(BaseModel):
    visits: list[VisitCreate] = Field(min_length=1, max_length=50)


class AIFinding(BaseModel):
    claim: str = Field(min_length=1, max_length=2000)
    source_quote: str = Field(min_length=1, max_length=2000)
    verified: bool = True


class AISuggestedTask(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_in_days: int = Field(ge=0, le=365)
    priority: str = Field(default="Normal", pattern="^(Low|Normal|High)$")


class AIHighRiskFlag(BaseModel):
    member_name: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=500)
    severity: str = Field(default="moderate", pattern="^(low|moderate|high)$")


class AIAnalysisResult(BaseModel):
    nmc_what_happened: str = Field(min_length=1, max_length=10000)
    nmc_so_what: str = Field(min_length=1, max_length=10000)
    nmc_what_next: str = Field(min_length=1, max_length=10000)
    findings: list[AIFinding] = Field(default_factory=list)
    suggested_tasks: list[AISuggestedTask] = Field(default_factory=list)
    high_risk_flags: list[AIHighRiskFlag] = Field(default_factory=list)


class AIAnalysisRead(AIAnalysisResult):
    model_config = ConfigDict(from_attributes=True)
    id: int
    visit_id: int
    model_name: str
    status: str
    error_message: str | None
    hitl_status: str
    created_at: datetime
    updated_at: datetime
    nmc_what_happened: str = Field(default="", max_length=10000)
    nmc_so_what: str = Field(default="", max_length=10000)
    nmc_what_next: str = Field(default="", max_length=10000)


class FollowUpTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    family_id: int
    visit_id: int
    assigned_student_id: int
    title: str
    due_date: date | None
    priority: str
    status: str
    created_from_ai: bool
    created_at: datetime


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None
    action: str
    resource_type: str
    resource_id: str
    metadata_json: dict
    timestamp: datetime
