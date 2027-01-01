import uuid

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel

THEME_VALUES = ("system", "light", "dark")


class ProfileRead(ORMModel):
    id: uuid.UUID
    email: str
    display_name: str | None = None
    avatar_data_url: str | None = None
    theme: str
    # Not columns. Set on the object by /auth/me so the frontend can decide
    # between "ask for a code" and "offer to set one up" without having to
    # re-derive the shop's policy for itself. Defaults keep every other
    # endpoint that returns a ProfileRead honest.
    mfa_required: bool = False
    mfa_satisfied: bool = True


class ProfileUpdate(BaseModel):
    avatar_data_url: str | None = Field(default=None, max_length=2_000_000)
    theme: str | None = None
