from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import create_token, current_user, verify_password
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .models import AIAnalysis, AuditLog, Family, FollowUpTask, User, Visit, VisitAttachment, VisitStatus
from .schemas import AIAnalysisRead, AIFinding, AISuggestedTask, AIHighRiskFlag, FamilyRead, SyncVisitsRequest, VisitCreate, VisitRead
from .seed import seed_demo
from .services.ai_service import AIError, generate_longitudinal_report, run_visit_analysis, verify_citations
from .services.clinical_math import compute_visit_metrics


ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=ROOT / "templates")
UPLOAD_DIR = Path(settings.upload_dir).resolve()


@asynccontextmanager
async def lifespan(_: FastAPI):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_demo(db)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


def page_context(request: Request, db: Session, active: str, **extra):
    user = current_user(request, db)
    if not user:
        return None
    return {"request": request, "user": user, "active": active, "today": date.today(), **extra}


def require_user(request: Request, db: Session) -> User:
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def require_faculty(user: User) -> None:
    if user.role != "faculty":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faculty access required")


def accessible_family(db: Session, user: User, family_id: int) -> Family:
    family = db.get(Family, family_id)
    if not family:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family not found")
    if user.role == "student":
        if family.assigned_student_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This family is not assigned to you")
    if user.role == "faculty":
        if family.faculty_mentor_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This family is not under your mentorship")
    return family


def accessible_visit(db: Session, user: User, visit_id: int) -> Visit:
    visit = db.get(Visit, visit_id)
    if not visit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visit not found")
    family = db.get(Family, visit.family_id)
    if not family:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family not found")
    if user.role == "student":
        if visit.student_id != user.id or family.assigned_student_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This visit is not part of your workload")
    if user.role == "faculty":
        if family.faculty_mentor_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This visit is not part of your cohort")
    return visit


def log_audit(db: Session, user: User | None, action: str, resource_type: str, resource_id, metadata: dict | None = None):
    db.add(AuditLog(user_id=user.id if user else None, action=action, resource_type=resource_type, resource_id=str(resource_id), metadata_json=metadata or {}))
    db.commit()


def faculty_name(db: Session, faculty_id: int) -> str:
    faculty = db.get(User, faculty_id)
    return faculty.full_name if faculty else "Faculty mentor"


def analysis_to_read(analysis: AIAnalysis) -> AIAnalysisRead:
    findings = [AIFinding.model_validate(f) for f in (analysis.extracted_findings_json or {}).get("findings") or []]
    tasks = [AISuggestedTask.model_validate(t) for t in (analysis.suggested_tasks_json or {}).get("tasks") or []]
    flags = [AIHighRiskFlag.model_validate(f) for f in (analysis.high_risk_flags_json or {}).get("flags") or []]
    return AIAnalysisRead(
        id=analysis.id,
        visit_id=analysis.visit_id,
        model_name=analysis.model_name,
        status=analysis.status,
        error_message=analysis.error_message,
        hitl_status=analysis.hitl_status,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
        nmc_what_happened=analysis.nmc_what_happened,
        nmc_so_what=analysis.nmc_so_what,
        nmc_what_next=analysis.nmc_what_next,
        findings=findings,
        suggested_tasks=tasks,
        high_risk_flags=flags,
    )


def process_ai_analysis(analysis_id: int, db: Session) -> None:
    analysis = None
    try:
        analysis = db.get(AIAnalysis, analysis_id)
        if not analysis:
            return
        analysis.status = "processing"
        db.commit()
        visit = db.get(Visit, analysis.visit_id)
        metrics = visit.computed_metrics_json or {}
        result = run_visit_analysis(visit, metrics)
        findings = verify_citations(visit.raw_notes, result.findings)
        analysis.nmc_what_happened = result.nmc_what_happened
        analysis.nmc_so_what = result.nmc_so_what
        analysis.nmc_what_next = result.nmc_what_next
        analysis.extracted_findings_json = {"findings": [f.model_dump() for f in findings]}
        analysis.suggested_tasks_json = {"tasks": [t.model_dump() for t in result.suggested_tasks]}
        analysis.high_risk_flags_json = {"flags": [f.model_dump() for f in result.high_risk_flags]}
        analysis.status = "completed"
        db.commit()
    except Exception as exc:  # noqa: BLE001
        analysis.status = "failed"
        analysis.error_message = str(exc)
        db.commit()
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def root(request: Request, db: Session = Depends(get_db)):
    if current_user(request, db):
        return RedirectResponse("/dashboard", status_code=303)
    return RedirectResponse("/login", status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    if current_user(request, db):
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": None, "today": date.today()})


@app.post("/login", response_class=HTMLResponse)
def login(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(request, "login.html", {"error": "The email or password is incorrect.", "today": date.today()}, status_code=400)
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie("access_token", create_token(user), httponly=True, samesite="lax", max_age=settings.access_token_expire_minutes * 60)
    return response


@app.post("/logout")
def logout():
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("access_token")
    return response


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    ctx = page_context(request, db, "dashboard")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    if user.role == "student":
        families = db.scalars(select(Family).where(Family.assigned_student_id == user.id).order_by(Family.family_code)).all()
        family_ids = [f.id for f in families]
        tasks: list[FollowUpTask] = []
        if family_ids:
            tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.assigned_student_id == user.id, FollowUpTask.family_id.in_(family_ids), FollowUpTask.status == "open")).all()
        high_risk = sum(1 for f in families if f.risk_level == "high")
        pending_ai = db.scalar(select(func.count(Visit.id)).where(Visit.student_id == user.id, Visit.status == "submitted")) or 0
        ctx.update(families=families, tasks=tasks, high_risk_count=high_risk, pending_ai_count=pending_ai)
    else:
        families = db.scalars(select(Family).where(Family.faculty_mentor_id == user.id).order_by(Family.risk_level, Family.family_code)).all()
        family_ids = [f.id for f in families]
        tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.family_id.in_(family_ids), FollowUpTask.status == "open")).all() if family_ids else []
        pending_signoffs = db.scalars(select(Visit).where(Visit.status == "submitted", Visit.family_id.in_(family_ids))).all()
        high_risk_count = sum(1 for f in families if f.risk_level == "high")
        ctx.update(families=families, tasks=tasks, pending_signoffs=pending_signoffs, high_risk_count=high_risk_count)
    return templates.TemplateResponse(request, "dashboard.html", ctx)


@app.get("/audit", response_class=HTMLResponse)
def audit_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    require_faculty(user)
    logs = db.scalars(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(200)).all()
    ctx = page_context(request, db, "audit")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(logs=logs)
    return templates.TemplateResponse(request, "audit.html", ctx)


@app.get("/families", response_class=HTMLResponse)
def families_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    stmt = select(Family)
    if user.role == "student":
        stmt = stmt.where(Family.assigned_student_id == user.id)
    else:
        stmt = stmt.where(Family.faculty_mentor_id == user.id)
    families = db.scalars(stmt.order_by(Family.family_code)).all()
    ctx = page_context(request, db, "families")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(families=families)
    return templates.TemplateResponse(request, "families.html", ctx)


@app.get("/families/{family_id}", response_class=HTMLResponse)
def family_detail(family_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    family = accessible_family(db, user, family_id)
    visits = db.scalars(select(Visit).where(Visit.family_id == family.id).order_by(Visit.visit_number, Visit.visit_date)).all()
    tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.family_id == family.id).order_by(FollowUpTask.created_at.desc())).all()
    ctx = page_context(request, db, "families")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(family=family, visits=visits, tasks=tasks, mentor=faculty_name(db, family.faculty_mentor_id), socioeconomic=compute_visit_metrics(family, {}))
    return templates.TemplateResponse(request, "family_detail.html", ctx)


@app.get("/visits/new", response_class=HTMLResponse)
def visits_new(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    families = db.scalars(select(Family).where(Family.assigned_student_id == user.id).order_by(Family.family_code)).all()
    ctx = page_context(request, db, "visits")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(families=families)
    return templates.TemplateResponse(request, "visits_new.html", ctx)


@app.get("/visits/{visit_id}", response_class=HTMLResponse)
def visit_detail(visit_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    analysis = db.scalar(select(AIAnalysis).where(AIAnalysis.visit_id == visit.id))
    attachments = db.scalars(select(VisitAttachment).where(VisitAttachment.visit_id == visit.id)).all()
    tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.visit_id == visit.id).order_by(FollowUpTask.created_at.desc())).all()
    ctx = page_context(request, db, "visits")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(visit=visit, analysis=analysis, attachments=attachments, tasks=tasks)
    return templates.TemplateResponse(request, "visit_detail.html", ctx)


@app.post("/visits/{visit_id}/status")
def update_visit_status(visit_id: int, request: Request, status_value: str = Form(...), remarks: str = Form(""), db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    visit.status = VisitStatus(status_value)
    if user.role == "faculty" and status_value == "signed_off":
        visit.faculty_remarks = remarks
    action = "FACULTY_SIGNOFF" if status_value == "signed_off" else "UPDATE_VISIT"
    log_audit(db, user, action, "visit", visit.id, {"status": status_value})
    return RedirectResponse(f"/visits/{visit.id}", status_code=303)


@app.post("/visits/{visit_id}/analyze")
def analyze_visit(visit_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    analysis = AIAnalysis(visit_id=visit.id, model_name=settings.llm_model, status="pending", hitl_status="pending_review")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    background_tasks.add_task(process_ai_analysis, analysis.id, db)
    if request.headers.get("HX-Request"):
        ctx = page_context(request, db, "visits")
        if not ctx:
            return RedirectResponse("/", status_code=303)
        ctx.update(analysis=analysis, visit=visit, attachments=[], tasks=[])
        return templates.TemplateResponse(request, "partials/ai_job_panel.html", ctx)
    return RedirectResponse(f"/visits/{visit.id}", status_code=303)


@app.post("/visits/{visit_id}/hitl/{action}")
def hitl_action(visit_id: int, action: str, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    analysis = db.scalar(select(AIAnalysis).where(AIAnalysis.visit_id == visit.id))
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    if action == "approve":
        analysis.hitl_status = "approved"
        tasks = [AISuggestedTask.model_validate(t) for t in (analysis.suggested_tasks_json or {}).get("tasks") or []]
        for task in tasks:
            db.add(
                FollowUpTask(
                    family_id=visit.family_id,
                    visit_id=visit.id,
                    assigned_student_id=visit.student_id,
                    title=task.title,
                    due_date=date.today() + timedelta(days=task.due_in_days),
                    priority=task.priority,
                    status="open",
                    created_from_ai=True,
                )
            )
    elif action == "reject":
        analysis.hitl_status = "rejected"
    analysis.updated_at = datetime.utcnow()
    db.commit()
    ctx = page_context(request, db, "visits")
    if not ctx:
        return RedirectResponse("/", status_code=303)
    ctx.update(analysis=analysis, visit=visit, attachments=[], tasks=[])
    return templates.TemplateResponse(request, "partials/ai_job_panel.html", ctx)


@app.post("/api/v1/visits/{visit_id}/analyze", response_model=AIAnalysisRead)
def api_analyze_visit(visit_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    analysis = AIAnalysis(visit_id=visit.id, model_name=settings.llm_model, status="pending", hitl_status="pending_review")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    background_tasks.add_task(process_ai_analysis, analysis.id, db)
    return analysis_to_read(analysis)


@app.get("/api/v1/analyses/{analysis_id}", response_model=AIAnalysisRead)
def api_analysis(analysis_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    analysis = db.get(AIAnalysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    visit = db.get(Visit, analysis.visit_id)
    if not visit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visit not found")
    accessible_visit(db, user, visit.id)
    return analysis_to_read(analysis)


@app.post("/api/v1/analyses/{analysis_id}/approve")
def api_analysis_approve(analysis_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    analysis = db.get(AIAnalysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    visit = accessible_visit(db, user, analysis.visit_id)
    analysis.hitl_status = "approved"
    analysis.updated_at = datetime.utcnow()
    tasks = [AISuggestedTask.model_validate(t) for t in (analysis.suggested_tasks_json or {}).get("tasks") or []]
    for task in tasks:
        db.add(
            FollowUpTask(
                family_id=visit.family_id,
                visit_id=visit.id,
                assigned_student_id=visit.student_id,
                title=task.title,
                due_date=date.today() + timedelta(days=task.due_in_days),
                priority=task.priority,
                status="open",
                created_from_ai=True,
            )
        )
    db.commit()
    return analysis_to_read(analysis)


@app.post("/api/v1/analyses/{analysis_id}/reject")
def api_analysis_reject(analysis_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    analysis = db.get(AIAnalysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    visit = accessible_visit(db, user, analysis.visit_id)
    analysis.hitl_status = "rejected"
    analysis.updated_at = datetime.utcnow()
    db.commit()
    return analysis_to_read(analysis)


@app.get("/api/v1/families", response_model=list[FamilyRead])
def api_families(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    stmt = select(Family)
    if user.role == "student":
        stmt = stmt.where(Family.assigned_student_id == user.id)
    else:
        stmt = stmt.where(Family.faculty_mentor_id == user.id)
    return db.scalars(stmt.order_by(Family.family_code)).all()


@app.get("/api/v1/families/{family_id}", response_model=FamilyRead)
def api_family(family_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    return accessible_family(db, user, family_id)


@app.get("/api/v1/visits", response_model=list[VisitRead])
def api_visits(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    if user.role == "faculty":
        visits = db.scalars(select(Visit).where(Visit.family_id.in_(select(Family.id).where(Family.faculty_mentor_id == user.id))).order_by(Visit.visit_date.desc(), Visit.visit_number.desc())).all()
    else:
        visits = db.scalars(select(Visit).where(Visit.student_id == user.id).order_by(Visit.visit_date.desc(), Visit.visit_number.desc())).all()
    return visits


@app.get("/api/v1/visits/{visit_id}", response_model=VisitRead)
def api_visit(visit_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    return VisitRead.model_validate(visit)


@app.post("/api/v1/visits", response_model=VisitRead, status_code=201)
def api_create_visit(payload: VisitCreate, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    family = accessible_family(db, user, payload.family_id)
    if payload.client_uuid:
        existing = db.scalar(select(Visit).where(Visit.client_uuid == payload.client_uuid))
        if existing:
            return VisitRead.model_validate(existing)
    visit = Visit(
        family_id=family.id,
        student_id=user.id,
        visit_number=payload.visit_number,
        visit_date=payload.visit_date,
        raw_notes=payload.raw_notes,
        vitals_json=payload.vitals_json,
        computed_metrics_json={},
        status="draft",
        client_uuid=payload.client_uuid or uuid4().hex,
    )
    from .services.clinical_math import compute_visit_metrics
    visit.computed_metrics_json = compute_visit_metrics(family, payload.vitals_json or {})
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return VisitRead.model_validate(visit)


@app.post("/api/v1/sync/visits")
def api_sync_visits(payload: SyncVisitsRequest, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    created = 0
    synced: list[VisitRead] = []
    for item in payload.visits:
        family = accessible_family(db, user, item.family_id)
        if item.client_uuid:
            existing = db.scalar(select(Visit).where(Visit.client_uuid == item.client_uuid))
            if existing:
                synced.append(VisitRead.model_validate(existing))
                continue
        visit = Visit(
            family_id=family.id,
            student_id=user.id,
            visit_number=item.visit_number,
            visit_date=item.visit_date,
            raw_notes=item.raw_notes,
            vitals_json=item.vitals_json,
            computed_metrics_json={},
            status="draft",
            client_uuid=item.client_uuid or uuid4().hex,
        )
        from .services.clinical_math import compute_visit_metrics
        visit.computed_metrics_json = compute_visit_metrics(family, item.vitals_json or {})
        db.add(visit)
        db.flush()
        created += 1
        synced.append(VisitRead.model_validate(visit))
    db.commit()
    return {"created": created, "visits": synced}


@app.get("/api/v1/families/{family_id}/trajectory")
def api_trajectory(family_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    family = accessible_family(db, user, family_id)
    visits = db.scalars(select(Visit).where(Visit.family_id == family.id).order_by(Visit.visit_date)).all()
    return generate_longitudinal_report(family, visits)


@app.get("/api/v1/visits/{visit_id}/attachments/{attachment_id}/download")
def api_download_attachment(visit_id: int, attachment_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    visit = accessible_visit(db, user, visit_id)
    attachment = db.get(VisitAttachment, attachment_id)
    if not attachment or attachment.visit_id != visit.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
    path = (UPLOAD_DIR / attachment.storage_path).resolve()
    if path.parent != UPLOAD_DIR or not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded file not found")
    return FileResponse(path, filename=attachment.filename, media_type=attachment.mime_type)


@app.post("/api/v1/tasks/{task_id}/complete")
def api_task_complete(task_id: int, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    task = db.get(FollowUpTask, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if user.role == "student" and task.assigned_student_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This task is not assigned to you")
    task.status = "done" if task.status == "open" else "open"
    db.commit()
    return {"id": task.id, "status": task.status}
