"""Deterministic clinical and socioeconomic math for FAP Copilot.

The local LLM must never compute medical or socioeconomic math. Every value
produced here is pure Python and unit tested.
"""

from datetime import date
from typing import Any


def compute_bmi(height_cm: float | None, weight_kg: float | None) -> dict:
    if height_cm is None or weight_kg is None or height_cm <= 0 or weight_kg <= 0:
        return {"valid": False, "reason": "height_and_weight_required", "height_cm": height_cm, "weight_kg": weight_kg}
    bmi = round(weight_kg / ((height_cm / 100) ** 2), 2)
    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 23.0:
        category = "Normal"
    elif bmi < 25.0:
        category = "Overweight"
    else:
        category = "Obese"
    return {"valid": True, "height_cm": height_cm, "weight_kg": weight_kg, "bmi": bmi, "category": category}


def compute_bp_stage(systolic_bp: int | None, diastolic_bp: int | None) -> dict:
    if systolic_bp is None or diastolic_bp is None or systolic_bp <= 0 or diastolic_bp <= 0:
        return {"valid": False, "reason": "bp_required", "systolic_bp": systolic_bp, "diastolic_bp": diastolic_bp}
    hypertensive_crisis = systolic_bp >= 180 and diastolic_bp >= 120
    if hypertensive_crisis:
        stage = "Hypertensive Crisis"
    elif systolic_bp >= 140 or diastolic_bp >= 100:
        stage = "Stage 2 Hypertension"
    elif systolic_bp >= 130 or diastolic_bp >= 90:
        stage = "Stage 1 Hypertension"
    elif systolic_bp >= 120 or diastolic_bp >= 80:
        stage = "Elevated"
    else:
        stage = "Normal"
    uncontrolled = stage in ("Stage 1 Hypertension", "Stage 2 Hypertension", "Hypertensive Crisis")
    return {
        "valid": True,
        "systolic_bp": systolic_bp,
        "diastolic_bp": diastolic_bp,
        "stage": stage,
        "uncontrolled": uncontrolled,
        "hypertensive_crisis": hypertensive_crisis,
    }


MODIFIED_BG_PRASAD_THRESHOLDS = [
    ("Class I", 3000),
    ("Class II", 2000),
    ("Class III", 1000),
    ("Class IV", 500),
]


def modified_bg_prasad_class(per_capita_monthly_income_inr: float) -> str:
    for label, threshold in MODIFIED_BG_PRASAD_THRESHOLDS:
        if per_capita_monthly_income_inr > threshold:
            return label
    return "Class V"


def compute_socioeconomic(per_capita_monthly_income_inr: float) -> dict:
    return {
        "per_capita_monthly_income_inr": round(per_capita_monthly_income_inr, 2),
        "modified_bg_prasad_class": modified_bg_prasad_class(per_capita_monthly_income_inr),
    }


def compute_dependency_ratio(dependents: int, working_age_members: int) -> float:
    if working_age_members <= 0:
        return 0.0
    return round(dependents / working_age_members, 2)


def detect_trends(member_visits: list[dict]) -> list[dict]:
    findings: list[dict] = []
    ordered = sorted([v for v in member_visits if v.get("visit_date")], key=lambda v: v["visit_date"])
    if len(ordered) < 2:
        return findings
    stages = [compute_bp_stage(v.get("systolic_bp"), v.get("diastolic_bp")) for v in ordered]
    stage_labels = [s.get("stage") for s in stages]
    if any(a != b for a, b in zip(stage_labels, stage_labels[1:])):
        findings.append({"type": "blood_pressure_trend", "severity": "high", "message": "Blood pressure stage changed across visits."})
    systolic_values = [v.get("systolic_bp") for v in ordered if v.get("systolic_bp")]
    if len(systolic_values) >= 2 and systolic_values[-1] - systolic_values[0] >= 10:
        findings.append({"type": "rising_systolic_bp", "severity": "high", "message": "Systolic blood pressure rose across visits."})
    weights = [v.get("weight_kg") for v in ordered if v.get("weight_kg")]
    if len(weights) >= 2:
        first_w, last_w = weights[0], weights[-1]
        if abs(last_w - first_w) / max(first_w, 1) > 0.05:
            findings.append({"type": "weight_change", "severity": "moderate", "message": "Weight changed by more than 5 percent across visits."})
    if any(s.get("uncontrolled") for s in stages):
        findings.append({"type": "persistent_uncontrolled_vitals", "severity": "high", "message": "Uncontrolled blood pressure persisted across visits."})
    if any(s.get("hypertensive_crisis") for s in stages):
        findings.append({"type": "hypertensive_crisis", "severity": "high", "message": "Hypertensive crisis threshold reached."})
    return findings


def compute_visit_metrics(family: Any, vitals_by_member: dict) -> dict:
    members_out: list[dict] = []
    flags: list[dict] = []
    for member in sorted(family.members or [], key=lambda m: (m.age or 0, m.name)):
        vit = vitals_by_member.get(member.name) or vitals_by_member.get(getattr(family, "head_of_family", None)) or {}
        bmi = compute_bmi(vit.get("height_cm"), vit.get("weight_kg"))
        bp = compute_bp_stage(vit.get("systolic_bp"), vit.get("diastolic_bp"))
        if bp.get("hypertensive_crisis"):
            flags.append({"member_name": member.name, "reason": "Hypertensive crisis threshold reached", "severity": "high"})
        members_out.append(
            {
                "name": member.name,
                "age": member.age,
                "sex": member.sex,
                "chronic_conditions": member.chronic_conditions or {},
                "bmi": bmi,
                "bp": bp,
                "blood_sugar_mgdl": vit.get("blood_sugar_mgdl"),
                "hemoglobin_gdl": vit.get("hemoglobin_gdl"),
            }
        )
    total_members = family.total_members or len(family.members or []) or 1
    per_capita = (family.monthly_income_inr or 0) / total_members if total_members > 0 else 0.0
    socioeconomic = compute_socioeconomic(per_capita)
    dependents = sum(1 for m in (family.members or []) if m.is_dependent)
    working_members = sum(1 for m in (family.members or []) if m.age is not None and 18 <= m.age <= 65 and not m.is_dependent)
    dependency_ratio = compute_dependency_ratio(dependents, working_members)
    return {
        "family_code": family.family_code,
        "village_name": family.village_name,
        "risk_level": family.risk_level,
        "members": members_out,
        "socioeconomic": socioeconomic,
        "dependency_ratio": dependency_ratio,
        "high_risk_flags": flags,
    }
