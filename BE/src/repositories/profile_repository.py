from typing import Dict

from sqlalchemy import select

from src.db.base import SessionLocal
from src.db.models import StudentProfile
from src.services.profile_service import normalize_profile


def get_profile_by_email(email: str) -> Dict[str, str]:
    cleaned = (email or "").strip().lower()
    if not cleaned:
        return normalize_profile({})

    with SessionLocal() as db:
        row = db.get(StudentProfile, cleaned)
        if row is None:
            return normalize_profile({})
        return normalize_profile(row.to_dict())


def save_profile_by_email(email: str, profile: Dict[str, str]) -> Dict[str, str]:
    cleaned = (email or "").strip().lower()
    if not cleaned:
        raise ValueError("Email is required to save profile.")

    normalized = normalize_profile(profile)
    with SessionLocal() as db:
        row = db.get(StudentProfile, cleaned)
        if row is None:
            row = StudentProfile(email=cleaned)
            db.add(row)

        row.student_name = normalized["student_name"]
        row.student_id = normalized["student_id"]
        row.home_class = normalized["home_class"]
        row.class_module = normalized["class_module"]
        row.course_name = normalized["course_name"]
        row.phone = normalized["phone"]
        row.default_lecturer_email = normalized["default_lecturer_email"]
        row.default_lecturer_name = normalized["default_lecturer_name"]
        db.commit()

    return normalized


def profile_exists_for_email(email: str) -> bool:
    cleaned = (email or "").strip().lower()
    if not cleaned:
        return False

    with SessionLocal() as db:
        row = db.scalar(select(StudentProfile.email).where(StudentProfile.email == cleaned))
        return row is not None
