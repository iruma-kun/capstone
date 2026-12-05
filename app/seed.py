from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import hash_password
from .models import Family, FamilyMember, FollowUpTask, User, Visit, VisitStatus
from .services.clinical_math import compute_visit_metrics


DEMO_PASSWORD = "demo1234"
STUDENT_EMAIL = "student@fap.test"
STUDENT2_EMAIL = "student2@fap.test"
FACULTY_EMAIL = "faculty@fap.test"


def _get_user(db: Session, email: str, full_name: str, role: str, roll_number: str | None = None):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, full_name=full_name, password_hash=hash_password(DEMO_PASSWORD), role=role, roll_number=roll_number)
        db.add(user)
        db.flush()
    else:
        user.full_name = full_name
        user.role = role
        user.roll_number = roll_number
    return user


def _add_member(family: Family, name: str, age: int | None, sex: str, relation: str, chronic: dict, immunization: str, is_dependent: bool = False):
    member = FamilyMember(
        family_id=family.id,
        name=name,
        age=age,
        sex=sex,
        relation_to_head=relation,
        chronic_conditions=chronic,
        immunization_status=immunization,
        is_dependent=is_dependent,
    )
    family.members.append(member)
    return member


def _add_visit(db: Session, family: Family, student_id: int, number: int, visit_date: date, raw_notes: str, vitals: dict, status: str):
    visit = Visit(
        family_id=family.id,
        student_id=student_id,
        visit_number=number,
        visit_date=visit_date,
        raw_notes=raw_notes,
        vitals_json=vitals,
        computed_metrics_json=compute_visit_metrics(family, vitals),
        status=status,
    )
    db.add(visit)
    db.flush()
    return visit


def seed_demo(db: Session) -> None:
    if db.scalar(select(func.count(Family.id))) > 0:
        return

    student = _get_user(db, STUDENT_EMAIL, "Aarav Sharma", "student", "2021-0142")
    student2 = _get_user(db, STUDENT2_EMAIL, "Meera Nair", "student", "2022-0077")
    faculty = _get_user(db, FACULTY_EMAIL, "Dr. Sunita Rao", "faculty")

    def new_family(code: str, village: str, head: str, student_id: int, total_members: int, income: int, risk: str, members: list, visits: list):
        family = Family(
            family_code=code,
            village_name=village,
            head_of_family=head,
            assigned_student_id=student_id,
            faculty_mentor_id=faculty.id,
            total_members=total_members,
            monthly_income_inr=income,
            risk_level=risk,
        )
        db.add(family)
        db.flush()
        for spec in members:
            name, age, sex, relation, chronic, immunization, is_dependent = spec
            family.members.append(FamilyMember(family_id=family.id, name=name, age=age, sex=sex, relation_to_head=relation, chronic_conditions=chronic, immunization_status=immunization, is_dependent=is_dependent))
        db.flush()
        for index, (number, visit_date, notes, vitals) in enumerate(visits):
            status = "signed_off" if index % 2 == 0 else "submitted"
            _add_visit(db, family, student_id, number, visit_date, notes, vitals, status)
        return family

    # Family 1: Khera - hypertension progression + diabetes
    f1 = new_family(
        "FAP-2026-001",
        "Khera",
        "Ramesh Kumar",
        student.id,
        4,
        12000,
        "high",
        [
            ("Ramesh Kumar", 58, "Male", "Self", {"hypertension": "Stage 1"}, "Up to date", False),
            ("Sunita Devi", 54, "Female", "Spouse", {"diabetes": "Type 2"}, "Up to date", False),
            ("Arun Kumar", 24, "Male", "Son", {}, "Up to date", False),
            ("Bhavna R.", 9, "Female", "Daughter", {}, "Partial", True),
        ],
        [
            (1, date(2026, 8, 14), "Ramesh BP 132 over 86. Sunita BP 138 over 88. Both Stage 1 at last check. Child Bhavna mild anemia Hb 9.8.", {"Ramesh Kumar": {"systolic_bp": 132, "diastolic_bp": 86, "height_cm": 150, "weight_kg": 42, "blood_sugar_mgdl": 102, "hemoglobin_gdl": 14.2}, "Sunita Devi": {"systolic_bp": 138, "diastolic_bp": 88, "height_cm": 148, "weight_kg": 55, "blood_sugar_mgdl": 110, "hemoglobin_gdl": 12.1}, "Arun Kumar": {"systolic_bp": 110, "diastolic_bp": 70, "height_cm": 165, "weight_kg": 18, "blood_sugar_mgdl": 82, "hemoglobin_gdl": 13.0}, "Bhavna R.": {"systolic_bp": 100, "diastolic_bp": 64, "height_cm": 130, "weight_kg": 16, "blood_sugar_mgdl": 95, "hemoglobin_gdl": 9.8}}),
            (2, date(2026, 9, 20), "Ramesh BP 145 over 92 now Stage 2. Sunita BP 142 over 90 Stage 2. Family income low.", {"Ramesh Kumar": {"systolic_bp": 145, "diastolic_bp": 92, "height_cm": 150, "weight_kg": 44, "blood_sugar_mgdl": 105, "hemoglobin_gdl": 13.8}, "Sunita Devi": {"systolic_bp": 142, "diastolic_bp": 90, "height_cm": 148, "weight_kg": 56, "blood_sugar_mgdl": 112, "hemoglobin_gdl": 11.9}, "Arun Kumar": {"systolic_bp": 112, "diastolic_bp": 72, "height_cm": 165, "weight_kg": 18, "blood_sugar_mgdl": 80, "hemoglobin_gdl": 13.2}, "Bhavna R.": {"systolic_bp": 102, "diastolic_bp": 66, "height_cm": 130, "weight_kg": 16, "blood_sugar_mgdl": 96, "hemoglobin_gdl": 10.1}}),
            (3, date(2026, 11, 2), "Ramesh BP 150 over 96 uncontrolled. Sunita BP 148 over 92. Need medication refill and diet counseling.", {"Ramesh Kumar": {"systolic_bp": 150, "diastolic_bp": 96, "height_cm": 152, "weight_kg": 45, "blood_sugar_mgdl": 108, "hemoglobin_gdl": 13.5}, "Sunita Devi": {"systolic_bp": 148, "diastolic_bp": 92, "height_cm": 149, "weight_kg": 57, "blood_sugar_mgdl": 115, "hemoglobin_gdl": 11.5}, "Arun Kumar": {"systolic_bp": 114, "diastolic_bp": 74, "height_cm": 165, "weight_kg": 17.5, "blood_sugar_mgdl": 81, "hemoglobin_gdl": 13.4}, "Bhavna R.": {"systolic_bp": 104, "diastolic_bp": 68, "height_cm": 131, "weight_kg": 16, "blood_sugar_mgdl": 97, "hemoglobin_gdl": 10.2}}),
        ],
    )

    # Family 2: Rampur - adolescent nutrition
    new_family(
        "FAP-2026-002",
        "Rampur",
        "Lakhman Singh",
        student.id,
        3,
        8000,
        "moderate",
        [
            ("Lakhman Singh", 47, "Male", "Self", {"anemia": "Mild"}, "Up to date", False),
            ("Kamla Devi", 43, "Female", "Spouse", {}, "Up to date", False),
            ("Ravi", 16, "Male", "Son", {"anemia": "Moderate"}, "Partial", False),
        ],
        [
            (1, date(2026, 7, 5), "Lakhman BP 128 over 82. Ravi low BMI 14.1 and mild anemia; mother spacing noted.", {"Lakhman Singh": {"systolic_bp": 128, "diastolic_bp": 82, "height_cm": 160, "weight_kg": 54, "blood_sugar_mgdl": 96, "hemoglobin_gdl": 13.0}, "Kamla Devi": {"systolic_bp": 120, "diastolic_bp": 76, "height_cm": 152, "weight_kg": 50, "blood_sugar_mgdl": 102, "hemoglobin_gdl": 12.4}, "Ravi": {"systolic_bp": 108, "diastolic_bp": 70, "height_cm": 150, "weight_kg": 14, "blood_sugar_mgdl": 85, "hemoglobin_gdl": 9.8}}),
            (2, date(2026, 9, 11), "Ravi weight 14.5 still low. BP stable. School attendance issue noted.", {"Lakhman Singh": {"systolic_bp": 126, "diastolic_bp": 80, "height_cm": 161, "weight_kg": 55, "blood_sugar_mgdl": 98, "hemoglobin_gdl": 13.2}, "Kamla Devi": {"systolic_bp": 122, "diastolic_bp": 78, "height_cm": 153, "weight_kg": 51, "blood_sugar_mgdl": 101, "hemoglobin_gdl": 12.2}, "Ravi": {"systolic_bp": 110, "diastolic_bp": 72, "height_cm": 150, "weight_kg": 14.5, "blood_sugar_mgdl": 86, "hemoglobin_gdl": 10.0}}),
            (3, date(2026, 11, 18), "Ravi BMI improved to 14.6. Continue iron supplementation. Follow up school nurse.", {"Lakhman Singh": {"systolic_bp": 130, "diastolic_bp": 84, "height_cm": 161, "weight_kg": 55, "blood_sugar_mgdl": 99, "hemoglobin_gdl": 13.4}, "Kamla Devi": {"systolic_bp": 124, "diastolic_bp": 78, "height_cm": 153, "weight_kg": 51, "blood_sugar_mgdl": 103, "hemoglobin_gdl": 12.3}, "Ravi": {"systolic_bp": 112, "diastolic_bp": 72, "height_cm": 150, "weight_kg": 14.6, "blood_sugar_mgdl": 85, "hemoglobin_gdl": 10.2}}),
        ],
    )

    # Family 3: Bhandar - mixed rural household
    new_family(
        "FAP-2026-003",
        "Bhandar",
        "Dhanpat Yadav",
        student.id,
        4,
        15000,
        "moderate",
        [
            ("Dhanpat Yadav", 63, "Male", "Self", {"hypertension": "Stage 1"}, "Up to date", False),
            ("Gomati Devi", 59, "Female", "Spouse", {"hypothyroidism": "Mild"}, "Up to date", False),
            ("Suresh Yadav", 28, "Male", "Son", {}, "Up to date", False),
            ("Pooja Yadav", 7, "Female", "Daughter", {}, "Partial", True),
        ],
        [
            (1, date(2026, 8, 22), "Dhanpat BP 130 over 84 Stage 1. Pooja immunization overdue.", {"Dhanpat Yadav": {"systolic_bp": 130, "diastolic_bp": 84, "height_cm": 168, "weight_kg": 52, "blood_sugar_mgdl": 97, "hemoglobin_gdl": 13.9}, "Gomati Devi": {"systolic_bp": 128, "diastolic_bp": 80, "height_cm": 160, "weight_kg": 50, "blood_sugar_mgdl": 100, "hemoglobin_gdl": 11.8}, "Suresh Yadav": {"systolic_bp": 116, "diastolic_bp": 74, "height_cm": 172, "weight_kg": 66, "blood_sugar_mgdl": 92, "hemoglobin_gdl": 14.6}, "Pooja Yadav": {"systolic_bp": 98, "diastolic_bp": 62, "height_cm": 125, "weight_kg": 14, "blood_sugar_mgdl": 89, "hemoglobin_gdl": 11.0}}),
            (2, date(2026, 10, 9), "Dhanpat BP 136 over 88 Stage 1 uncontrolled trend. Suresh BMI 22.3 overweight.", {"Dhanpat Yadav": {"systolic_bp": 136, "diastolic_bp": 88, "height_cm": 168, "weight_kg": 53, "blood_sugar_mgdl": 98, "hemoglobin_gdl": 13.6}, "Gomati Devi": {"systolic_bp": 132, "diastolic_bp": 86, "height_cm": 161, "weight_kg": 51, "blood_sugar_mgdl": 101, "hemoglobin_gdl": 11.9}, "Suresh Yadav": {"systolic_bp": 118, "diastolic_bp": 76, "height_cm": 172, "weight_kg": 76, "blood_sugar_mgdl": 90, "hemoglobin_gdl": 14.8}, "Pooja Yadav": {"systolic_bp": 100, "diastolic_bp": 64, "height_cm": 126, "weight_kg": 14, "blood_sugar_mgdl": 90, "hemoglobin_gdl": 11.2}}),
            (3, date(2026, 11, 25), "Dhanpat BP 142 over 90 Stage 1. Continue diet control. Referral to community clinic advised.", {"Dhanpat Yadav": {"systolic_bp": 142, "diastolic_bp": 90, "height_cm": 168, "weight_kg": 54, "blood_sugar_mgdl": 99, "hemoglobin_gdl": 13.7}, "Gomati Devi": {"systolic_bp": 134, "diastolic_bp": 84, "height_cm": 161, "weight_kg": 51, "blood_sugar_mgdl": 102, "hemoglobin_gdl": 12.0}, "Suresh Yadav": {"systolic_bp": 120, "diastolic_bp": 74, "height_cm": 172, "weight_kg": 77, "blood_sugar_mgdl": 91, "hemoglobin_gdl": 14.9}, "Pooja Yadav": {"systolic_bp": 102, "diastolic_bp": 66, "height_cm": 127, "weight_kg": 14, "blood_sugar_mgdl": 91, "hemoglobin_gdl": 11.3}}),
        ],
    )

    # Family 4: Sultanpur - student2 household
    new_family(
        "FAP-2026-004",
        "Sultanpur",
        "Hakim Khan",
        student2.id,
        3,
        10000,
        "low",
        [
            ("Hakim Khan", 52, "Male", "Self", {"diabetes": "Type 2"}, "Up to date", False),
            ("Zulekha Khan", 48, "Female", "Spouse", {"diabetes": "Type 2"}, "Up to date", False),
            ("Aman Khan", 19, "Male", "Son", {}, "Up to date", False),
        ],
        [
            (1, date(2026, 9, 2), "Both adults Type 2 diabetes. BP 118 over 76 controlled. Diet logs maintained.", {"Hakim Khan": {"systolic_bp": 118, "diastolic_bp": 76, "height_cm": 172, "weight_kg": 55, "blood_sugar_mgdl": 102, "hemoglobin_gdl": 13.4}, "Zulekha Khan": {"systolic_bp": 122, "diastolic_bp": 78, "height_cm": 165, "weight_kg": 58, "blood_sugar_mgdl": 108, "hemoglobin_gdl": 11.9}, "Aman Khan": {"systolic_bp": 108, "diastolic_bp": 68, "height_cm": 175, "weight_kg": 68, "blood_sugar_mgdl": 86, "hemoglobin_gdl": 14.2}}),
            (2, date(2026, 10, 25), "HbA1c records pending. Weight stable. Follow up clinic.", {"Hakim Khan": {"systolic_bp": 120, "diastolic_bp": 76, "height_cm": 172, "weight_kg": 56, "blood_sugar_mgdl": 100, "hemoglobin_gdl": 13.5}, "Zulekha Khan": {"systolic_bp": 124, "diastolic_bp": 80, "height_cm": 165, "weight_kg": 58, "blood_sugar_mgdl": 106, "hemoglobin_gdl": 12.0}, "Aman Khan": {"systolic_bp": 110, "diastolic_bp": 70, "height_cm": 175, "weight_kg": 68, "blood_sugar_mgdl": 87, "hemoglobin_gdl": 14.3}}),
            (3, date(2026, 11, 30), "Family healthy. No new flags. Prepare FAP 3-year report inputs.", {"Hakim Khan": {"systolic_bp": 116, "diastolic_bp": 74, "height_cm": 172, "weight_kg": 56, "blood_sugar_mgdl": 99, "hemoglobin_gdl": 13.6}, "Zulekha Khan": {"systolic_bp": 120, "diastolic_bp": 78, "height_cm": 165, "weight_kg": 58, "blood_sugar_mgdl": 105, "hemoglobin_gdl": 12.1}, "Aman Khan": {"systolic_bp": 108, "diastolic_bp": 68, "height_cm": 175, "weight_kg": 68, "blood_sugar_mgdl": 86, "hemoglobin_gdl": 14.4}}),
        ],
    )

    db.add(
        FollowUpTask(
            family_id=f1.id,
            visit_id=db.scalar(select(Visit.id).where(Visit.family_id == f1.id).order_by(Visit.visit_number.desc()).limit(1)),
            assigned_student_id=student.id,
            title="Repeat BP log for Ramesh Kumar before next visit",
            due_date=date(2026, 12, 20),
            priority="High",
            status="open",
            created_from_ai=True,
        )
    )

    db.commit()
