"""The Mold Designer: topographic jewelry pieces and casting molds.

Two loops, deliberately separate. **Preview** resolves the area, fetches
elevation and shades a picture — no STL, no database row — because that's what
Patti sits in while adjusting settings. **Designs** are saved recipes, and
their STLs are regenerated on download rather than stored, which is why a
saved design costs about 100 KB instead of tens of megabytes.

A download therefore does real work (0.2-1.2 s of CPU and up to 266 MB), not
just a byte copy. That's why it queues behind other jobs like everything else
here, and why the print quality is a download-time choice.
"""
import base64
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.models.mold_job import MoldJob
from app.schemas.mold_job import (
    MoldFileKind,
    MoldJobCreate,
    MoldJobRead,
    MoldOptions,
    MoldPreviewRead,
    MoldPreviewRequest,
)
from app.services import mold_service

router = APIRouter(prefix="/mold-designer", tags=["mold-designer"])

# Required by the data providers, not decoration: Nominatim's usage policy
# requires attribution for place lookups, and crediting NOAA NCEI for the
# elevation data is expected practice. The UI shows these verbatim.
ATTRIBUTION = [
    "Place lookup: map data © OpenStreetMap contributors",
    "Elevation: NOAA NCEI DEM global mosaic",
]


def _to_read(job: MoldJob) -> MoldJobRead:
    return MoldJobRead(
        id=job.id,
        name=job.name,
        place_query=job.place_query,
        miles=job.miles,
        bbox=job.bbox,
        settings=job.settings,
        info=job.info,
        preview_bytes=job.preview_bytes,
        last_error=job.last_error,
        created_at=job.created_at,
        preview_url=f"/mold-designer/designs/{job.id}/preview" if job.preview_key else None,
        downloads={
            quality: f"/mold-designer/designs/{job.id}/files/{{kind}}?quality={quality}"
            for quality in mold_service.RESOLUTIONS
        },
    )


@router.get("/options", response_model=MoldOptions)
def get_options(_user=Depends(get_current_user)) -> MoldOptions:
    """The form's fields, choices and limits, straight from the dataclass."""
    return MoldOptions(
        fields=mold_service.settings_schema(),
        resolutions=mold_service.RESOLUTIONS,
        default_resolution=mold_service.DEFAULT_RESOLUTION,
        attribution=ATTRIBUTION,
    )


@router.post("/preview", response_model=MoldPreviewRead)
def preview(payload: MoldPreviewRequest, _user=Depends(get_current_user)) -> MoldPreviewRead:
    png, info, bbox, suggested = mold_service.render_preview(
        place=payload.place, miles=payload.miles, bbox=payload.bbox, values=payload.settings
    )
    return MoldPreviewRead(
        png_base64=base64.b64encode(png).decode("ascii"),
        info=info,
        bbox=bbox,
        suggested_name=suggested,
        # Returned with the preview so the form can grey out fields that the
        # settings she just chose have made irrelevant.
        inert_fields=mold_service.inert_fields(payload.settings, bool(payload.place)),
    )


@router.post("/designs", response_model=MoldJobRead, status_code=status.HTTP_201_CREATED)
def create_design(
    payload: MoldJobCreate,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> MoldJobRead:
    job = mold_service.create_job(
        db,
        name=payload.name,
        place=payload.place,
        miles=payload.miles,
        bbox=payload.bbox,
        values=payload.settings,
    )
    return _to_read(job)


@router.get("/designs", response_model=list[MoldJobRead])
def list_designs(
    db: Session = Depends(get_db), _user=Depends(get_current_user)
) -> list[MoldJobRead]:
    return [_to_read(job) for job in mold_service.list_jobs(db)]


@router.get("/designs/{design_id}", response_model=MoldJobRead)
def get_design(
    design_id: uuid.UUID, db: Session = Depends(get_db), _user=Depends(get_current_user)
) -> MoldJobRead:
    return _to_read(mold_service.get_job_or_404(db, design_id))


@router.get("/designs/{design_id}/preview")
def get_design_preview(
    design_id: uuid.UUID, db: Session = Depends(get_db), _user=Depends(get_current_user)
) -> Response:
    job = mold_service.get_job_or_404(db, design_id)
    return Response(
        content=mold_service.read_preview(job),
        media_type="image/png",
        # Immutable: a design's settings never change, so neither does its
        # preview. Same policy as product photos.
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )


@router.get("/designs/{design_id}/files/{kind}")
def download_design_file(
    design_id: uuid.UUID,
    kind: MoldFileKind,
    background: BackgroundTasks,
    quality: str = Query(default=mold_service.DEFAULT_RESOLUTION),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Response:
    """Regenerate one STL and hand it back.

    `quality` picks the mesh spacing, which is why it isn't part of the saved
    design: the same piece serves a resin printer at 0.1 mm and an FDM one at
    0.2 mm, four times smaller. Only the requested file is generated — asking
    for the positive doesn't also build the mold.
    """
    job = mold_service.get_job_or_404(db, design_id)
    res_mm = mold_service.resolution_mm(quality)

    outdir, paths = mold_service.render_models(job, res_mm, mode=kind)
    # Whatever happens next, the temp directory goes away. Registered before
    # the read so an exception mid-response can't leak it.
    background.add_task(shutil.rmtree, outdir, ignore_errors=True)

    wanted = next((p for p in paths if Path(p).name.endswith(f"_{kind}.stl")), None)
    if wanted is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"The engine produced no {kind} file.",
        )
    data = Path(wanted).read_bytes()

    if job.last_error:
        job.last_error = None
        db.commit()

    return Response(
        content=data,
        media_type="model/stl",
        headers={
            "Content-Disposition": f'attachment; filename="{job.name}_{kind}_{quality}.stl"',
            # Regenerated per request and never identical across qualities;
            # nothing here is worth a cache entry.
            "Cache-Control": "no-store",
        },
    )


@router.delete("/designs/{design_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_design(
    design_id: uuid.UUID, db: Session = Depends(get_db), _user=Depends(get_current_user)
) -> Response:
    mold_service.delete_job(db, design_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
