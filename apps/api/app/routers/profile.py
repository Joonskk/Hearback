from fastapi import APIRouter

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.models import UserProfile
from app.schemas import UserProfileFields

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("")
def get_profile(user: CurrentUserDep, session: SessionDep) -> UserProfileFields:
    # No row yet: an empty UserProfile has None for every answer.
    profile = session.get(UserProfile, user.id) or UserProfile()
    return UserProfileFields.model_validate(profile)


@router.put("")
def save_profile(
    data: UserProfileFields, user: CurrentUserDep, session: SessionDep
) -> UserProfileFields:
    # merge() updates the user's row, or adds it the first time.
    session.merge(UserProfile(user_id=user.id, **data.model_dump()))
    session.commit()
    return data
