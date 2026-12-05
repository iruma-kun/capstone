import time

from app.schemas import AIFinding
from app.services.ai_service import verify_citations
from app.models import FollowUpTask
from tests.conftest import login


def _sync_visit(client, family_id: int, client_uuid: str, notes: str, vitals: dict) -> dict:
    payload = {
        "visits": [
            {
                "family_id": family_id,
                "visit_number": 9,
                "visit_date": "2026-12-02",
                "raw_notes": notes,
                "vitals_json": {"Ramesh Kumar": vitals},
                "client_uuid": client_uuid,
            }
        ]
    }
    response = client.post("/api/v1/sync/visits", json=payload)
    assert response.status_code == 200
    return response.json()


def test_offline_sync_is_idempotent(client):
    student_client = login(client, "student@fap.test")
    family_id = student_client.get("/api/v1/families").json()[0]["id"]
    payload = {
        "visits": [
            {
                "family_id": family_id,
                "visit_number": 9,
                "visit_date": "2026-12-01",
                "raw_notes": "Ramesh BP 150 over 96.",
                "vitals_json": {"systolic_bp": 150, "diastolic_bp": 96},
                "client_uuid": "fap-sync-1",
            }
        ]
    }
    first = student_client.post("/api/v1/sync/visits", json=payload)
    assert first.status_code == 200
    assert first.json()["created"] == 1
    second = student_client.post("/api/v1/sync/visits", json=payload)
    assert second.status_code == 200
    assert second.json()["created"] == 0


def test_ai_mock_analysis_citation_grounding_and_hitl(client):
    student_client = login(client, "student@fap.test")
    family_id = student_client.get("/api/v1/families").json()[0]["id"]
    sync = _sync_visit(
        student_client,
        family_id,
        "fap-ai-1",
        "Ramesh Kumar BP 185 over 122 hypertensive crisis. Sunita Devi BP 148 over 92.",
        {"systolic_bp": 185, "diastolic_bp": 122, "height_cm": 152, "weight_kg": 45},
    )
    visit_id = sync["visits"][0]["id"]

    analysis_response = student_client.post(f"/api/v1/visits/{visit_id}/analyze")
    assert analysis_response.status_code == 200
    analysis_id = analysis_response.json()["id"]

    status = "processing"
    analysis = {}
    for _ in range(40):
        analysis_response = student_client.get(f"/api/v1/analyses/{analysis_id}")
        analysis = analysis_response.json()
        status = analysis.get("status")
        if status in ("completed", "failed"):
            break
        time.sleep(0.1)
    assert status == "completed"
    assert len(analysis["findings"]) > 0
    assert all(f["verified"] for f in analysis["findings"])


def test_verify_citations_marks_unverified_quotes(client):
    findings = [AIFinding(claim="Unverified claim", source_quote="NOT PRESENT IN NOTES", verified=True)]
    result = verify_citations("Ramesh BP 150 over 96.", findings)
    assert result[0].verified is False

    findings = [AIFinding(claim="Verified claim", source_quote="Ramesh BP 150 over 96.", verified=True)]
    result = verify_citations("Ramesh BP 150 over 96.", findings)
    assert result[0].verified is True


def test_hitl_approve_creates_follow_up_tasks(client, db):
    from app.models import FollowUpTask

    student_client = login(client, "student@fap.test")
    family_id = student_client.get("/api/v1/families").json()[0]["id"]
    sync = _sync_visit(
        student_client,
        family_id,
        "fap-ai-2",
        "Ramesh Kumar BP 185 over 122 hypertensive crisis.",
        {"systolic_bp": 185, "diastolic_bp": 122, "height_cm": 152, "weight_kg": 45},
    )
    visit_id = sync["visits"][0]["id"]
    analysis_response = student_client.post(f"/api/v1/visits/{visit_id}/analyze")
    analysis_id = analysis_response.json()["id"]
    for _ in range(40):
        response = student_client.get(f"/api/v1/analyses/{analysis_id}")
        if response.json().get("status") in ("completed", "failed"):
            break
        time.sleep(0.1)
    assert response.json()["status"] == "completed"

    approve_response = student_client.post(f"/api/v1/analyses/{analysis_id}/approve")
    assert approve_response.status_code == 200
    from sqlalchemy import select

    tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.visit_id == visit_id)).all()
    assert len(tasks) > 0
    assert tasks[0].created_from_ai is True
    assert tasks[0].status == "open"
