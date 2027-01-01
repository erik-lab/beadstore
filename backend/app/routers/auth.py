import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.config import get_settings
from app.core.security import CurrentUser, get_current_user, get_current_user_any_factor
from app.models.profile import Profile
from app.schemas.profile import THEME_VALUES, ProfileRead, ProfileUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


# Deliberately the one endpoint that does NOT require a second factor: it is
# how the frontend discovers that one is needed. Gate it and a user who has
# not enrolled yet can never load the app far enough to enrol.
@router.get("/me", response_model=ProfileRead)
def read_me(
    current_user: CurrentUser = Depends(get_current_user_any_factor),
    db: Session = Depends(get_db),
):
    profile = db.get(Profile, uuid.UUID(current_user.id))
    # Told to the client rather than inferred there, so the rule lives in one
    # place. `mfa_required` is the shop's policy; `mfa_satisfied` is whether
    # this particular session has met it.
    profile.mfa_required = get_settings().require_mfa
    profile.mfa_satisfied = current_user.has_second_factor
    return profile


@router.patch("/me", response_model=ProfileRead)
def update_me(
    payload: ProfileUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.theme is not None and payload.theme not in THEME_VALUES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"theme must be one of {THEME_VALUES}",
        )

    profile = db.get(Profile, uuid.UUID(current_user.id))
    update_fields = payload.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
