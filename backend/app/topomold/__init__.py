"""The topographic mold engine.

Adopted from https://github.com/erik-lab/topo-mold (commit b7ba4ae). The
engine is one module with no global state apart from a small geocoding cache,
and every step is a plain function, so the web app calls the steps it needs
rather than the whole pipeline: a preview skips STL writing entirely.

`app.services.mold_service` is the only thing that should import this.
"""
from app.topomold.engine import (  # noqa: F401
    DOWNLOAD_PX,
    Settings,
    area_aspect,
    build_heights,
    get_elevation,
    png_bytes,
    preview_rgb,
    resolve_area,
    run,
    slug,
    write_models,
)

__all__ = [
    "DOWNLOAD_PX",
    "Settings",
    "area_aspect",
    "build_heights",
    "get_elevation",
    "png_bytes",
    "preview_rgb",
    "resolve_area",
    "run",
    "slug",
    "write_models",
]
