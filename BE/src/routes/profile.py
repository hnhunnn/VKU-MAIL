from fastapi import APIRouter, HTTPException

from src.schemas.profile import ProfileResponse, ProfileSessionRequest, SaveProfileRequest, StudentProfile
from src.services.account_service import get_student_profile, update_student_profile
from src.services.profile_service import normalize_profile

router = APIRouter(tags=["profile"])


def _to_schema(profile: dict) -> StudentProfile:
    normalized = normalize_profile(profile)
    return StudentProfile(**normalized)


@router.post("/profile/load", response_model=ProfileResponse)
def load_profile(payload: ProfileSessionRequest) -> ProfileResponse:
    try:
        profile = get_student_profile(payload.session_token)
        return ProfileResponse(profile=_to_schema(profile))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/profile/save", response_model=ProfileResponse)
def save_profile(payload: SaveProfileRequest) -> ProfileResponse:
    try:
        profile = update_student_profile(
            payload.session_token,
            payload.model_dump(exclude={"session_token"}),
        )
        return ProfileResponse(profile=_to_schema(profile))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
