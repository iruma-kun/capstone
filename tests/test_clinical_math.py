from app.services.clinical_math import (
    compute_bmi,
    compute_bp_stage,
    compute_dependency_ratio,
    compute_socioeconomic,
    detect_trends,
)


def test_bmi_asian_indian_boundaries():
    result = compute_bmi(150, 45)
    assert result["valid"] is True
    assert result["bmi"] == 20.0
    assert result["category"] == "Normal"


def test_bmi_underweight():
    assert compute_bmi(140, 30)["category"] == "Underweight"


def test_bmi_overweight_and_obese():
    assert compute_bmi(150, 53)["category"] == "Overweight"
    assert compute_bmi(150, 70)["category"] == "Obese"


def test_bmi_requires_height_and_weight():
    assert compute_bmi(None, 45)["valid"] is False


def test_bp_stages():
    assert compute_bp_stage(110, 70)["stage"] == "Normal"
    assert compute_bp_stage(125, 82)["stage"] == "Elevated"
    assert compute_bp_stage(130, 90)["stage"] == "Stage 1 Hypertension"
    assert compute_bp_stage(145, 92)["stage"] == "Stage 2 Hypertension"
    assert compute_bp_stage(185, 122)["stage"] == "Hypertensive Crisis"


def test_bp_hypertensive_crisis_flag():
    result = compute_bp_stage(180, 120)
    assert result["hypertensive_crisis"] is True
    assert result["uncontrolled"] is True


def test_bg_prasad_class_boundaries():
    assert compute_socioeconomic(5000)["modified_bg_prasad_class"] == "Class I"
    assert compute_socioeconomic(2500)["modified_bg_prasad_class"] == "Class II"
    assert compute_socioeconomic(1500)["modified_bg_prasad_class"] == "Class III"
    assert compute_socioeconomic(600)["modified_bg_prasad_class"] == "Class IV"
    assert compute_socioeconomic(400)["modified_bg_prasad_class"] == "Class V"


def test_dependency_ratio():
    assert compute_dependency_ratio(2, 4) == 0.5
    assert compute_dependency_ratio(0, 4) == 0.0


def test_trend_detector_rises_blood_pressure():
    visits = [
        {"visit_date": "2026-08-01", "systolic_bp": 132, "diastolic_bp": 86, "weight_kg": 42},
        {"visit_date": "2026-10-01", "systolic_bp": 148, "diastolic_bp": 92, "weight_kg": 43},
    ]
    findings = detect_trends(visits)
    types = [f["type"] for f in findings]
    assert "blood_pressure_trend" in types
    assert "persistent_uncontrolled_vitals" in types


def test_trend_detector_weight_change():
    visits = [
        {"visit_date": "2026-08-01", "systolic_bp": 120, "diastolic_bp": 76, "weight_kg": 20},
        {"visit_date": "2026-10-01", "systolic_bp": 120, "diastolic_bp": 76, "weight_kg": 17},
    ]
    findings = detect_trends(visits)
    assert any(f["type"] == "weight_change" for f in findings)
