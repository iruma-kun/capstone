from tests.conftest import login


def test_student_cannot_view_other_students_family(client, client2):
    student_client = login(client, "student@fap.test")
    student2_client = login(client2, "student2@fap.test")
    own_families = student_client.get("/api/v1/families").json()
    assert len(own_families) == 3
    other_families = student2_client.get("/api/v1/families").json()
    assert len(other_families) == 1
    other_family_id = other_families[0]["id"]

    response = student_client.get(f"/api/v1/families/{other_family_id}")
    assert response.status_code == 403


def test_student_cannot_access_other_students_visit(client, client2):
    student_client = login(client, "student@fap.test")
    student2_client = login(client2, "student2@fap.test")
    other_visits = student2_client.get("/api/v1/visits").json()
    assert len(other_visits) >= 1
    other_visit_id = other_visits[0]["id"]

    response = student_client.get(f"/api/v1/visits/{other_visit_id}")
    assert response.status_code == 403


def test_student_cannot_download_other_students_attachment(client, client2, db):
    from app.models import Visit, VisitAttachment

    student_client = login(client, "student@fap.test")
    student2_client = login(client2, "student2@fap.test")
    other_visits = student2_client.get("/api/v1/visits").json()
    other_visit_id = other_visits[0]["id"]
    visit = db.get(Visit, other_visit_id)
    attachment = VisitAttachment(visit_id=visit.id, file_type="image", filename="lab.jpg", storage_path="x/lab.jpg", mime_type="image/jpeg", file_size=10)
    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    response = student_client.get(f"/api/v1/visits/{other_visit_id}/attachments/{attachment.id}/download")
    assert response.status_code == 403


def test_faculty_can_access_cohort_family(client, client2):
    faculty_client = login(client, "faculty@fap.test")
    families = faculty_client.get("/api/v1/families").json()
    assert len(families) >= 1
    response = faculty_client.get(f"/api/v1/families/{families[0]['id']}")
    assert response.status_code == 200
