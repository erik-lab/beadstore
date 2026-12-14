"""Running the topographic mold engine on behalf of the web app.

Three things this module exists to do that the engine deliberately leaves to
its host (see docs/design/mold-designer.md):

**Hold one job at a time.** A 50 mm round piece at 0.1 mm peaks at 266 MB —
measured, not estimated — and the app shares a small instance with everything
else. Two at once is how it runs out of memory, so jobs queue.

**Keep the elevation cache off the ephemeral disk.** Designs are regenerated
from their settings on download rather than stored as STLs, which makes the
NOAA cache load-bearing: without it every download would depend on NOAA being
reachable at that moment. Cached tiles go in the object store and are copied
into a scratch directory for the engine, which wants a real path.

**Translate the engine's exceptions.** It raises ValueError, LookupError,
RuntimeError and OSError with messages written for people; this decides which
of those a user should see and which becomes a generic 502.
"""
import json
import math
import os
import shutil
import tempfile
import threading
import urllib.error
import uuid
from dataclasses import asdict, fields

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.storage import StorageError, get_object_store, validate_key
from app.models.mold_job import MoldJob
from app.topomold import engine

# One job at a time, with a bounded wait rather than an immediate refusal:
# this is a one-person tool, so queueing behind a 1-second render is kinder
# than telling Patti to try again. The wait is capped so a wedged job can't
# hang every later request forever.
_JOB_LOCK = threading.Lock()
JOB_WAIT_SECONDS = 60

# Where NOAA tiles live in the bucket. Lowercase first segment, because
# storage.validate_key insists on it.
DEM_CACHE_PREFIX = "dem-cache"

# res_mm is not part of a saved design: it's chosen per download so one design
# serves both a resin and an FDM printer. These are what the UI offers.
RESOLUTIONS = {
    "resin": 0.1,
    "fdm": 0.2,
}
DEFAULT_RESOLUTION = "fdm"

# Settings fields the caller may set. res_mm is excluded on purpose (above);
# mode is excluded because which files to write is decided per download.
_ENGINE_FIELDS = {f.name for f in fields(engine.Settings)}
EDITABLE_SETTINGS = sorted(_ENGINE_FIELDS - {"res_mm", "mode"})

# Which fields have no effect given other fields, so the form can grey them
# out. This mirrors App._refresh() in the original desktop window; it lives
# here, server-side, because a copy in the frontend would drift from
# Settings.check(). Each entry: field -> (reason, predicate on settings).
_INERT_RULES: dict[str, tuple[str, object]] = {
    "aspect": (
        "Only applies to a place lookup, and not to round pieces.",
        lambda s, has_place: not has_place or s.get("shape") == "round",
    ),
    "land_exag": (
        "No effect in the stylized style while depth fitting is on.",
        lambda s, has_place: s.get("style") == "stylized" and bool(s.get("fit_depth", True)),
    ),
    "sea_exag": (
        "Only applies to the realistic style.",
        lambda s, has_place: s.get("style") != "realistic",
    ),
}
for _stylized_only in (
    "smooth_mm", "coast_smooth_mm", "water_steps", "step_mm", "steps_follow", "min_feature_mm",
):
    _INERT_RULES[_stylized_only] = (
        "Only applies to the stylized style.",
        lambda s, has_place: s.get("style") != "stylized",
    )


def inert_fields(values: dict, has_place: bool) -> dict[str, str]:
    """Fields that would have no effect, mapped to why. Empty when all matter."""
    return {
        name: reason
        for name, (reason, applies) in _INERT_RULES.items()
        if applies(values, has_place)
    }


# The order and grouping the form shows. Sorting alphabetically put "Piece
# size", "Shape" and "Style" — the three that change everything — in the
# middle of a jumble, so the order is stated rather than derived. Any field
# missing here falls to the end, so a new engine setting still appears.
_FIELD_GROUPS: list[tuple[str, list[str]]] = [
    ("The piece", ["size_mm", "shape", "aspect", "style"]),
    ("Depth", ["max_depth_mm", "fit_depth", "base_mm"]),
    ("Stylized look", ["smooth_mm", "coast_smooth_mm", "water_steps", "step_mm",
                       "steps_follow", "min_feature_mm"]),
    ("Emphasis", ["land_exag", "sea_exag"]),
    ("The mold", ["wall_mm", "floor_mm"]),
]


def _ordered_fields() -> list[tuple[str, str]]:
    """(field, group) in display order, with anything unlisted at the end."""
    ordered = [(name, group) for group, names in _FIELD_GROUPS for name in names]
    placed = {name for name, _ in ordered}
    ordered += [(name, "Other") for name in EDITABLE_SETTINGS if name not in placed]
    return [(name, group) for name, group in ordered if name in set(EDITABLE_SETTINGS)]


def settings_schema() -> list[dict]:
    """The form's field list, derived from the dataclass so it can't drift."""
    defaults = engine.Settings()
    described = {
        "size_mm": ("Piece size (mm)", "Longest side, or the diameter if round.", 1, 500),
        "shape": ("Shape", "Outline of the piece.", None, None),
        "aspect": ("Width / height", "Proportions of the area around a place.", 0.2, 5),
        "max_depth_mm": ("Max depth (mm)", "The cast is never thicker than this.", None, None),
        "fit_depth": ("Fill the depth", "Stretch the relief to fill the max depth.", None, None),
        "base_mm": ("Base (mm)", "Solid material under the lowest point.", 0, None),
        "land_exag": ("Land emphasis", "Vertical exaggeration above sea level.", 0, None),
        "sea_exag": ("Sea emphasis", "Vertical exaggeration below sea level.", 0, None),
        "style": ("Style", "Stylized terraces, or true terrain.", None, None),
        "smooth_mm": ("Smoothing (mm)", "How much land detail is smoothed away.", 0, None),
        "coast_smooth_mm": ("Coast smoothing (mm)", "How much the coastline is smoothed.", 0, None),
        "water_steps": ("Water steps", "Terraces below the waterline.", 2, None),
        "step_mm": ("Step height (mm)", "Height of each terrace.", 0.2, 5),
        "steps_follow": ("Steps follow", "The sea floor, or bands along the coast.", None, None),
        "min_feature_mm": ("Smallest feature (mm)", "Patches narrower than this are merged away.", 0, None),
        "wall_mm": ("Mold rim (mm)", "Width of the mold's rim.", 0, None),
        "floor_mm": ("Mold floor (mm)", "Floor under the deepest cavity.", 0, None),
    }
    choices = {
        "shape": ["rectangle", "round", "oval"],
        "style": ["stylized", "realistic"],
        "steps_follow": ["depth", "shore"],
    }
    schema = []
    for name, group in _ordered_fields():
        label, help_text, lo, hi = described.get(name, (name, "", None, None))
        value = getattr(defaults, name)
        schema.append({
            "name": name,
            "group": group,
            "label": label,
            "help": help_text,
            "default": value,
            "type": "choice" if name in choices else ("bool" if isinstance(value, bool) else "number"),
            "choices": choices.get(name),
            "min": lo,
            "max": hi,
            # Only meaningful for water_steps, but stating it beats the
            # frontend guessing from the default's type.
            "integer": isinstance(value, int) and not isinstance(value, bool),
        })
    return schema


def build_settings(values: dict, res_mm: float | None = None, mode: str = "both") -> engine.Settings:
    """A validated engine Settings from a dict of form values."""
    unknown = sorted(set(values) - _ENGINE_FIELDS)
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Not settings this tool has: {', '.join(unknown)}",
        )
    kwargs = {k: v for k, v in values.items() if k in EDITABLE_SETTINGS}
    if res_mm is not None:
        kwargs["res_mm"] = res_mm
    kwargs["mode"] = mode
    try:
        built = engine.Settings(**kwargs)
        built.check()
    except ValueError as exc:
        # Settings.check() messages are written for people, so they pass
        # through as-is: "no room left for land: base 1.5 mm + 4 steps ..."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except TypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return built


def resolution_mm(name: str | None) -> float:
    key = (name or DEFAULT_RESOLUTION).lower()
    if key not in RESOLUTIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown print quality {name!r}. Choose one of: {', '.join(RESOLUTIONS)}.",
        )
    return RESOLUTIONS[key]


# ------------------------------------------------------------------ running

def _dem_key(bbox: list[float]) -> str:
    """Bucket key for a cached NOAA tile, keyed by area like the engine is."""
    return validate_key(f"{DEM_CACHE_PREFIX}/{_dem_filename(bbox)}")


def _dem_filename(bbox: list[float]) -> str:
    """The exact name get_elevation() looks for in its cache directory.

    Duplicated from the engine rather than imported because the engine builds
    it inline. test_mold_designer pins the two together, so a change there
    fails a test instead of silently re-downloading every tile.
    """
    w, s, e, n = bbox
    return f"dem_{w:.5f}_{s:.5f}_{e:.5f}_{n:.5f}_{engine.DOWNLOAD_PX}.tif"


def _seed_cache_from_bucket(scratch: str, bbox: list[float]) -> bool:
    """Put a cached tile where the engine will find it. True if it was there."""
    key = _dem_key(bbox)
    store = get_object_store()
    try:
        if not store.exists(key):
            return False
        data = store.get(key)
    except StorageError:
        # A cache miss and an unreachable bucket are the same to the caller:
        # the engine downloads from NOAA instead. Not worth failing the job.
        return False
    with open(os.path.join(scratch, _dem_filename(bbox)), "wb") as handle:
        handle.write(data)
    return True


def _save_cache_to_bucket(scratch: str, bbox: list[float]) -> None:
    path = os.path.join(scratch, _dem_filename(bbox))
    if not os.path.exists(path):
        return
    try:
        with open(path, "rb") as handle:
            get_object_store().put(_dem_key(bbox), handle.read(), "image/tiff")
    except StorageError:
        # The design still works; the next download just re-fetches from NOAA.
        pass


def _clean_info(info: dict) -> dict:
    """The engine's info dict, JSON-safe.

    `water` and `inside` are boolean numpy grids — megabytes, and not
    serializable. The rest are numpy scalars, which json refuses.
    """
    out = {}
    for key, value in info.items():
        if key in ("water", "inside"):
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        out[key] = number if math.isfinite(number) else None
    return out


def _as_http(exc: Exception) -> HTTPException:
    """The engine's exception contract, mapped to responses."""
    if isinstance(exc, LookupError):
        # "Place not found. Try adding a state or country." — written for users.
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    if isinstance(exc, RuntimeError):
        # NOAA answered with something that wasn't elevation data, often an
        # error JSON under HTTP 200. The detail is useful to us and noise to
        # Patti, so it goes to the log and she gets the short version.
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The elevation service returned something unexpected. Please try again.",
        )
    if isinstance(exc, (OSError, urllib.error.URLError)):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not reach the elevation service. Please try again in a moment.",
        )
    raise exc


class _Scratch:
    """A temp directory for one engine run, seeded from and saved to the bucket."""

    def __init__(self, bbox: list[float] | None):
        self.bbox = bbox
        self.path = ""
        self.was_cached = False

    def __enter__(self) -> "_Scratch":
        self.path = tempfile.mkdtemp(prefix="moldjob-")
        if self.bbox:
            self.was_cached = _seed_cache_from_bucket(self.path, self.bbox)
        return self

    def __exit__(self, *exc_info) -> None:
        if self.bbox and not self.was_cached:
            _save_cache_to_bucket(self.path, self.bbox)
        shutil.rmtree(self.path, ignore_errors=True)


def _acquire() -> None:
    if not _JOB_LOCK.acquire(timeout=JOB_WAIT_SECONDS):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Another mold is still being generated. These run one at a time because each "
                "one needs a lot of memory. Please try again in a moment."
            ),
        )


def render_preview(
    place: str | None,
    miles: float | None,
    bbox: list[float] | None,
    values: dict,
) -> tuple[bytes, dict, list[float], str]:
    """Resolve, fetch, build and shade — without writing any STL.

    Returns (png bytes, info, resolved bbox, default name). This is the loop
    Patti sits in while adjusting settings, so it skips write_models entirely:
    about 0.2-1.2 s once the area is cached.
    """
    # The preview is rendered at the finer of the two print qualities, so what
    # she approves is what the resin download produces. The picture is 360 px
    # either way, so this costs memory, not pixels.
    built = build_settings(values, res_mm=RESOLUTIONS["resin"])
    _acquire()
    try:
        resolved_bbox, dem, default_name = engine.resolve_area(
            place=place, miles=miles, bbox=bbox, log=_discard,
            aspect=engine.area_aspect(built),
        )
        with _Scratch(list(resolved_bbox) if resolved_bbox else None) as scratch:
            z, resolved_bbox = engine.get_elevation(resolved_bbox, dem, scratch.path, _discard)
            heights, dx, dy, info = engine.build_heights(z, resolved_bbox, built, _discard)
            png = engine.png_bytes(engine.preview_rgb(heights, dx, dy, info))
        return png, _clean_info(info), list(resolved_bbox), default_name
    except Exception as exc:  # noqa: BLE001 - mapped to HTTP by contract
        raise _as_http(exc)
    finally:
        _JOB_LOCK.release()


def render_models(job: MoldJob, res_mm: float, mode: str = "both") -> tuple[str, list[str]]:
    """Regenerate a saved design's STLs into a fresh temp directory.

    The caller owns the returned directory and must remove it once the files
    have been streamed. Regeneration is what makes a design cost ~100 KB
    instead of tens of megabytes; it's deterministic because the stored
    bounding box pins the area and the cached tile pins the data.
    """
    built = build_settings(job.settings, res_mm=res_mm, mode=mode)
    outdir = tempfile.mkdtemp(prefix="moldout-")
    _acquire()
    try:
        with _Scratch(job.bbox) as scratch:
            z, bbox = engine.get_elevation(job.bbox, None, scratch.path, _discard)
            heights, dx, dy, _ = engine.build_heights(z, bbox, built, _discard)
            paths = engine.write_models(heights, dx, dy, built, outdir, job.name, _discard)
        return outdir, paths
    except Exception as exc:  # noqa: BLE001 - mapped to HTTP by contract
        shutil.rmtree(outdir, ignore_errors=True)
        raise _as_http(exc)
    finally:
        _JOB_LOCK.release()


def _discard(*_args) -> None:
    """The engine logs progress by calling this. Nothing needs it yet."""


# ------------------------------------------------------------------ the table

def create_job(
    db: Session,
    name: str,
    place: str | None,
    miles: float | None,
    bbox: list[float] | None,
    values: dict,
) -> MoldJob:
    png, info, resolved_bbox, default_name = render_preview(place, miles, bbox, values)

    slug = engine.slug(name) if name else default_name
    if not slug:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Give the design a name — letters, digits, dots and underscores.",
        )
    if len(slug) > 120:
        slug = slug[:120]

    job = MoldJob(
        id=uuid.uuid4(),
        name=slug,
        place_query=(place or None),
        miles=miles,
        bbox_west=resolved_bbox[0],
        bbox_south=resolved_bbox[1],
        bbox_east=resolved_bbox[2],
        bbox_north=resolved_bbox[3],
        # The *complete* resolved settings, not just what Patti changed. A
        # design regenerated months later must come out the same piece, and it
        # wouldn't if an unset field picked up a new engine default.
        settings_json=json.dumps({k: v for k, v in asdict(build_settings(values)).items()
                                  if k in EDITABLE_SETTINGS}, sort_keys=True),
        info_json=json.dumps(info, sort_keys=True),
        preview_bytes=len(png),
    )
    job.preview_key = validate_key(f"molds/{job.id}/preview.png")

    store = get_object_store()
    try:
        store.put(job.preview_key, png, "image/png")
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not save the preview image: {exc}",
        )

    db.add(job)
    try:
        db.commit()
    except Exception:
        # Don't leave a preview in the bucket that no row points at.
        db.rollback()
        try:
            store.delete(job.preview_key)
        except StorageError:
            pass
        raise
    db.refresh(job)
    return job


def list_jobs(db: Session) -> list[MoldJob]:
    return db.query(MoldJob).order_by(MoldJob.created_at.desc()).all()


def get_job_or_404(db: Session, job_id: uuid.UUID) -> MoldJob:
    job = db.get(MoldJob, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mold design not found")
    return job


def read_preview(job: MoldJob) -> bytes:
    if not job.preview_key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No preview for this design")
    try:
        return get_object_store().get(job.preview_key)
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"The preview image could not be read from storage: {exc}",
        )


def delete_job(db: Session, job_id: uuid.UUID) -> None:
    job = get_job_or_404(db, job_id)
    preview_key = job.preview_key

    db.delete(job)
    db.commit()

    # After the row, as in product_images: the worst case is an orphaned
    # object, not a row pointing at a file that's gone. The cached NOAA tile
    # is deliberately left alone — it's shared by area, so another design may
    # still want it, and it costs ~9 MB.
    if preview_key:
        try:
            get_object_store().delete(preview_key)
        except StorageError:
            pass
