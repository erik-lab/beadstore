"""A saved topographic mold design.

A row is a *recipe*, not a pile of files. The STLs are regenerated from the
recipe when Patti downloads them, so what's stored is the settings, the
resolved area and the preview picture — about 100 KB a run instead of 8-80 MB.
See docs/design/mold-designer.md for why that trade was chosen.

The important column is the bounding box, and the important thing about it is
that it is the *resolved* area, never the place name Patti typed. Regenerating
from "Monterey, California" would re-ask Nominatim, and Nominatim's top answer
can change — it currently returns Monterey *County*, whose centre is inland,
not the bay. A saved design that quietly became a different place the next
time it was downloaded would be a bad way to find that out. Storing the box
also keeps geocoding off the download path entirely, which keeps us well
inside Nominatim's one-request-per-second policy.

Settings and info are JSON-encoded Text with property accessors, matching
`inventory_intake.attributes_json` — edited and read as a whole, never
queried field by field.
"""
import json
import uuid

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import AuditMixin, TimestampMixin, UUIDPKMixin


class MoldJob(UUIDPKMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "mold_jobs"

    # What Patti called it, and the file-name stem. Already passed through the
    # engine's slug(), which keeps only letters, digits, "." and "_".
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # What she typed, kept only to show in the inventory. Never used to
    # regenerate — see the module docstring.
    place_query: Mapped[str | None] = mapped_column(String(300), nullable=True)
    miles: Mapped[float | None] = mapped_column(Float, nullable=True)
    # The resolved area. This is what regeneration uses.
    bbox_west: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_south: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_east: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_north: Mapped[float] = mapped_column(Float, nullable=False)
    # The whole Settings dataclass as JSON, minus res_mm, which is chosen at
    # download time so one design can serve both a resin and an FDM printer.
    settings_json: Mapped[str] = mapped_column(Text, nullable=False)
    # The engine's info dict with its two numpy arrays dropped: scale,
    # elevation range, effective exaggeration, cast depth.
    info_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The shaded preview, in the same bucket as product photos.
    preview_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preview_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Set when a regeneration failed, so the inventory can say so rather than
    # offering a download that won't work.
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def bbox(self) -> list[float]:
        return [self.bbox_west, self.bbox_south, self.bbox_east, self.bbox_north]

    @property
    def settings(self) -> dict:
        return _loads_dict(self.settings_json)

    @property
    def info(self) -> dict:
        return _loads_dict(self.info_json)


def _loads_dict(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        loaded = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}
