import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class MoldArea(BaseModel):
    """Where the piece comes from: a place and a width, or a box.

    Exactly one, matching the engine's own rule. A GeoTIFF upload is the
    engine's third option and is deliberately not offered here — see
    docs/design/mold-designer.md.
    """

    place: str | None = Field(default=None, max_length=300)
    miles: float | None = Field(default=None, gt=0, le=500)
    bbox: list[float] | None = Field(default=None, min_length=4, max_length=4)

    @model_validator(mode="after")
    def exactly_one_source(self) -> "MoldArea":
        has_place = bool(self.place and self.place.strip())
        has_bbox = self.bbox is not None
        if has_place == has_bbox:
            raise ValueError("Give either a place name or a bounding box, not both.")
        if has_place and not self.miles:
            raise ValueError("A place needs a width in miles.")
        if has_bbox:
            west, south, east, north = self.bbox
            if not (west < east and south < north):
                raise ValueError(
                    "A bounding box must be west, south, east, north with west < east "
                    "and south < north."
                )
            if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
                raise ValueError("Bounding box coordinates are out of range.")
        return self


class MoldPreviewRequest(MoldArea):
    # Only the engine's own Settings fields are accepted; the service rejects
    # anything else by name rather than ignoring it.
    settings: dict[str, Any] = Field(default_factory=dict)


class MoldJobCreate(MoldPreviewRequest):
    name: str = Field(min_length=1, max_length=120)


class MoldPreviewRead(BaseModel):
    """A preview that was never saved: the picture plus what it came out as."""

    png_base64: str
    info: dict[str, float | None]
    bbox: list[float]
    suggested_name: str
    inert_fields: dict[str, str]


class MoldJobRead(BaseModel):
    id: uuid.UUID
    name: str
    place_query: str | None
    miles: float | None
    bbox: list[float]
    settings: dict[str, Any]
    info: dict[str, float | None]
    preview_bytes: int | None
    last_error: str | None
    created_at: datetime
    # Relative to the API root, like the product-image URLs: the client's base
    # URL already carries the /api/v1 prefix.
    preview_url: str | None
    downloads: dict[str, str]


class MoldOptions(BaseModel):
    """Everything the form needs, derived server-side so it can't drift."""

    fields: list[dict[str, Any]]
    resolutions: dict[str, float]
    default_resolution: str
    attribution: list[str]


MoldFileKind = Literal["positive", "mold"]
