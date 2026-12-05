import enum
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Role(str, enum.Enum):
    student = "student"
    faculty = "faculty"


class FamilyRiskLevel(str, enum.Enum):
    low = "low"
    moderate = "moderate"
    high = "high"


class VisitStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    signed_off = "signed_off"


class AIStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class HITLStatus(str, enum.Enum):
    pending_review = "pending_review"
    approved = "approved"
    rejected = "rejected"


class TaskStatus(str, enum.Enum):
    open = "open"
    done = "done"


class AttachmentType(str, enum.Enum):
    image = "image"
    audio = "audio"
    pdf = "pdf"
    text = "text"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30))
    roll_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    assigned_families: Mapped[list["Family"]] = relationship(back_populates="assigned_student", foreign_keys="Family.assigned_student_id")
    mentored_families: Mapped[list["Family"]] = relationship(back_populates="faculty_mentor", foreign_keys="Family.faculty_mentor_id")
    student_visits: Mapped[list["Visit"]] = relationship(back_populates="student", foreign_keys="Visit.student_id")


class Family(Base):
    __tablename__ = "families"

    id: Mapped[int] = mapped_column(primary_key=True)
    family_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    village_name: Mapped[str] = mapped_column(String(120))
    head_of_family: Mapped[str] = mapped_column(String(120))
    assigned_student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    faculty_mentor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    total_members: Mapped[int] = mapped_column(Integer, default=1)
    monthly_income_inr: Mapped[int] = mapped_column(Integer, default=0)
    housing_type: Mapped[str] = mapped_column(String(60), default="Pucca")
    water_source: Mapped[str] = mapped_column(String(60), default="Borewell")
    sanitation_type: Mapped[str] = mapped_column(String(60), default="Toilet")
    risk_level: Mapped[str] = mapped_column(String(20), default="low")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    assigned_student: Mapped[User] = relationship(back_populates="assigned_families", foreign_keys="Family.assigned_student_id")
    faculty_mentor: Mapped[User] = relationship(back_populates="mentored_families", foreign_keys="Family.faculty_mentor_id")
    members: Mapped[list["FamilyMember"]] = relationship(back_populates="family", cascade="all, delete-orphan")
    visits: Mapped[list["Visit"]] = relationship(back_populates="family", cascade="all, delete-orphan")
    follow_up_tasks: Mapped[list["FollowUpTask"]] = relationship(back_populates="family", cascade="all, delete-orphan")


class FamilyMember(Base):
    __tablename__ = "family_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id"))
    name: Mapped[str] = mapped_column(String(120))
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sex: Mapped[str] = mapped_column(String(10), default="Male")
    relation_to_head: Mapped[str] = mapped_column(String(40), default="Self")
    chronic_conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    immunization_status: Mapped[str] = mapped_column(String(40), default="Unknown")
    is_dependent: Mapped[bool] = mapped_column(Boolean, default=False)
    family: Mapped[Family] = relationship(back_populates="members")


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    visit_number: Mapped[int] = mapped_column(Integer, default=1)
    visit_date: Mapped[date] = mapped_column(Date)
    raw_notes: Mapped[str] = mapped_column(Text, default="")
    vitals_json: Mapped[dict] = mapped_column(JSON, default=dict)
    computed_metrics_json: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    faculty_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    client_uuid: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    family: Mapped[Family] = relationship(back_populates="visits")
    student: Mapped[User] = relationship(back_populates="student_visits")
    analysis: Mapped["AIAnalysis | None"] = relationship(back_populates="visit")
    attachments: Mapped[list["VisitAttachment"]] = relationship(back_populates="visit", cascade="all, delete-orphan")
    follow_up_tasks: Mapped[list["FollowUpTask"]] = relationship(back_populates="visit", cascade="all, delete-orphan")


class VisitAttachment(Base):
    __tablename__ = "visit_attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"))
    file_type: Mapped[str] = mapped_column(String(20))
    filename: Mapped[str] = mapped_column(String(255))
    storage_path: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(120), default="application/octet-stream")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    visit: Mapped[Visit] = relationship(back_populates="attachments")


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"), unique=True)
    model_name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    nmc_what_happened: Mapped[str] = mapped_column(Text, default="")
    nmc_so_what: Mapped[str] = mapped_column(Text, default="")
    nmc_what_next: Mapped[str] = mapped_column(Text, default="")
    extracted_findings_json: Mapped[dict] = mapped_column(JSON, default=dict)
    suggested_tasks_json: Mapped[dict] = mapped_column(JSON, default=dict)
    high_risk_flags_json: Mapped[dict] = mapped_column(JSON, default=dict)
    hitl_status: Mapped[str] = mapped_column(String(20), default="pending_review")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    visit: Mapped[Visit] = relationship(back_populates="analysis")


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id"))
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"))
    assigned_student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(200))
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="Normal")
    status: Mapped[str] = mapped_column(String(20), default="open")
    created_from_ai: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    family: Mapped[Family] = relationship(back_populates="follow_up_tasks")
    visit: Mapped[Visit] = relationship(back_populates="follow_up_tasks")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    resource_type: Mapped[str] = mapped_column(String(60))
    resource_id: Mapped[str] = mapped_column(String(60))
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
