"""Tests for the Mold Designer.

These run the real engine, with no network, by seeding the object store with
synthetic terrain under the key the service caches NOAA tiles at. That's the
offline hook the original repo's notes describe (assumptions-and-lessons.md
§12), adapted to the bucket-backed cache: the service copies the tile into the
engine's scratch directory, the engine finds it already there, and nothing is
downloaded.

Driving it that way rather than mocking the engine is deliberate. The parts
most likely to break are the seams — the cache filename, the settings
contract, the info dict's numpy values — and a mock would agree with whatever
the seam currently does.
"""
import base64
import math
import uuid

import pytest

from app.core import storage
from app.core.config import get_settings
from app.models.mold_job import MoldJob
from app.services import mold_service
from app.topomold import engine

settings = get_settings()

pytest.importorskip("numpy")
pytest.importorskip("tifffile")
import numpy as np  # noqa: E402
import tifffile  # noqa: E402

# A small coastal box. Values are only ever compared against themselves.
BBOX = [-122.05, 36.50, -121.75, 36.70]


@pytest.fixture(autouse=True)
def _temp_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_backend", "local")
    monkeypatch.setattr(settings, "storage_local_root", str(tmp_path / "objects"))
    monkeypatch.setattr(settings, "storage_public_base_url", "")
    storage.get_object_store.cache_clear()
    yield
    storage.get_object_store.cache_clear()


def synthetic_terrain(nx=300, ny=200, bbox=BBOX) -> bytes:
    """A GeoTIFF with land, a coastline and a sea floor.

    A ramp from below to above sea level guarantees both water (so the
    stylized terraces have something to do) and land, plus enough noise that
    smoothing and the small-feature merge aren't no-ops.
    """
    rng = np.random.default_rng(7)
    ramp = np.linspace(-800.0, 600.0, nx)[None, :] * np.ones((ny, 1))
    noise = rng.normal(0, 40, (ny, nx)).cumsum(axis=0) / max(ny ** 0.5, 1)
    z = (ramp + noise).astype(np.float32)

    west, south, east, north = bbox
    import io

    buffer = io.BytesIO()
    tifffile.imwrite(
        buffer,
        z,
        extratags=[
            (33550, "d", 3, ((east - west) / nx, (north - south) / ny, 0.0), True),
            (33922, "d", 6, (0.0, 0.0, 0.0, west, north, 0.0), True),
        ],
    )
    return buffer.getvalue()


@pytest.fixture()
def seeded_terrain():
    """Put synthetic terrain where the service's cache lookup will find it."""
    store = storage.get_object_store()
    store.put(mold_service._dem_key(BBOX), synthetic_terrain(), "image/tiff")
    return BBOX


def create_design(client, auth_headers, name="test_bay", **overrides):
    body = {
        "name": name,
        "bbox": BBOX,
        "settings": {"size_mm": 25, "shape": "rectangle", "style": "stylized"},
    }
    body.update(overrides)
    return client.post("/api/v1/mold-designer/designs", json=body, headers=auth_headers)


# --------------------------------------------------------------- the seam

def test_the_cache_filename_matches_what_the_engine_looks_for():
    """The one piece of duplicated knowledge in the service.

    `_dem_filename` reproduces a name the engine builds inline. If the engine's
    format ever changes, the cache silently stops hitting and every download
    re-fetches 9 MB from NOAA — slow, and invisible. So: seed a directory
    using the service's name, and assert the engine reads it without
    downloading. Nothing is stubbed; if it tried the network it would fail.
    """
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / mold_service._dem_filename(BBOX)
        path.write_bytes(synthetic_terrain())

        z, bbox = engine.get_elevation(BBOX, None, scratch, log=lambda *a: None)

    assert z.shape == (200, 300)
    assert list(bbox) == BBOX


def test_a_seeded_tile_means_no_download(seeded_terrain, monkeypatch):
    """The bucket cache has to actually prevent the NOAA call."""
    def explode(*_args, **_kwargs):
        raise AssertionError("NOAA was called even though the tile was cached")

    monkeypatch.setattr(engine, "fetch_ncei", explode)
    png, info, bbox, _name = mold_service.render_preview(None, None, BBOX, {"size_mm": 25})
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert bbox == BBOX


# --------------------------------------------------------- settings contract

def test_an_impossible_depth_budget_reports_the_engines_own_words():
    """Settings.check() messages are written for people, so they pass through."""
    with pytest.raises(Exception) as exc:
        mold_service.build_settings(
            {"water_steps": 6, "step_mm": 2.5, "base_mm": 1.5, "max_depth_mm": 10}
        )
    assert exc.value.status_code == 400
    assert "no room left for land" in exc.value.detail


def test_an_unknown_setting_is_named_rather_than_ignored():
    with pytest.raises(Exception) as exc:
        mold_service.build_settings({"size_mm": 30, "sparkliness": 11})
    assert exc.value.status_code == 400
    assert "sparkliness" in exc.value.detail


def test_the_client_cannot_choose_the_mesh_spacing_or_mode():
    """res_mm is a download-time choice and mode is per request.

    Letting a saved design pin res_mm would mean one printer per design, and
    the whole point of regenerating is that it doesn't.
    """
    assert "res_mm" not in mold_service.EDITABLE_SETTINGS
    assert "mode" not in mold_service.EDITABLE_SETTINGS

    built = mold_service.build_settings({"res_mm": 0.01, "mode": "positive"}, res_mm=0.2)
    assert built.res_mm == 0.2
    assert built.mode == "both"


def test_every_engine_setting_is_either_editable_or_deliberately_excluded():
    """Guards against the engine growing a field the form never learns about."""
    from dataclasses import fields

    known = {f.name for f in fields(engine.Settings)}
    assert known - set(mold_service.EDITABLE_SETTINGS) == {"res_mm", "mode"}
    # And every editable field is described for the form.
    described = {f["name"] for f in mold_service.settings_schema()}
    assert described == set(mold_service.EDITABLE_SETTINGS)


@pytest.mark.parametrize(
    "values,has_place,expected_inert,expected_live",
    [
        ({"style": "stylized", "shape": "rectangle"}, True, {"land_exag", "sea_exag"}, {"smooth_mm"}),
        ({"style": "realistic", "shape": "rectangle"}, True, {"smooth_mm", "water_steps"}, {"sea_exag", "land_exag"}),
        ({"style": "stylized", "shape": "round"}, True, {"aspect"}, {"smooth_mm"}),
        ({"style": "stylized", "shape": "oval"}, False, {"aspect"}, {"step_mm"}),
        ({"style": "stylized", "fit_depth": False}, True, {"sea_exag"}, {"land_exag"}),
    ],
)
def test_inert_fields_match_the_documented_rules(values, has_place, expected_inert, expected_live):
    """The greyed-out rules live server-side so the form can't drift from them."""
    inert = mold_service.inert_fields(values, has_place)
    assert expected_inert <= set(inert), f"expected inert: {expected_inert - set(inert)}"
    assert not (expected_live & set(inert)), f"wrongly inert: {expected_live & set(inert)}"
    assert all(reason for reason in inert.values()), "every inert field needs a reason"


# ------------------------------------------------------------- the lifecycle

def test_a_design_round_trips(client, auth_headers, db_session, seeded_terrain):
    resp = create_design(client, auth_headers, name="Monterey Bay!!")
    assert resp.status_code == 201, resp.text
    body = resp.json()

    # slug() keeps letters, digits, dots and underscores.
    assert body["name"] == "monterey_bay"
    assert body["bbox"] == BBOX
    assert body["preview_bytes"] > 0
    assert body["preview_url"] == f"/mold-designer/designs/{body['id']}/preview"
    assert set(body["downloads"]) == set(mold_service.RESOLUTIONS)

    listed = client.get("/api/v1/mold-designer/designs", headers=auth_headers)
    assert [row["id"] for row in listed.json()] == [body["id"]]

    preview = client.get(f"/api/v1{body['preview_url']}", headers=auth_headers)
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "image/png"
    assert preview.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_the_stored_settings_are_a_complete_snapshot(client, auth_headers, seeded_terrain):
    """A design regenerated later must be the same piece.

    It wouldn't be if unset fields resolved against whatever the engine's
    defaults happen to be at download time, so the whole resolved set is
    stored, not just what was supplied.
    """
    body = create_design(client, auth_headers, settings={"size_mm": 25}).json()
    assert set(body["settings"]) == set(mold_service.EDITABLE_SETTINGS)
    assert body["settings"]["size_mm"] == 25
    assert body["settings"]["style"] == engine.Settings().style


def test_the_place_name_is_kept_for_display_but_not_used_to_regenerate(db_session):
    """Regenerating from a name would re-ask Nominatim, whose answer can move."""
    job = MoldJob(
        id=uuid.uuid4(), name="x", place_query="Monterey, California", miles=25,
        bbox_west=BBOX[0], bbox_south=BBOX[1], bbox_east=BBOX[2], bbox_north=BBOX[3],
        settings_json="{}",
    )
    db_session.add(job)
    db_session.commit()
    assert job.bbox == BBOX
    assert job.place_query == "Monterey, California"


def test_both_print_qualities_download_and_differ_in_size(client, auth_headers, seeded_terrain):
    """The claim the UI rests on: one design, two printers, ~4x the detail."""
    body = create_design(client, auth_headers).json()
    sizes = {}
    for quality in ("fdm", "resin"):
        resp = client.get(
            f"/api/v1/mold-designer/designs/{body['id']}/files/positive",
            params={"quality": quality}, headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"] == "model/stl"
        assert f"{quality}.stl" in resp.headers["content-disposition"]
        # Binary STL: 80-byte header, 4-byte count, then 50 bytes per triangle.
        count = int.from_bytes(resp.content[80:84], "little")
        assert len(resp.content) == 84 + 50 * count
        sizes[quality] = len(resp.content)

    # Triangle count scales with 1/res^2, so halving the spacing is ~4x.
    ratio = sizes["resin"] / sizes["fdm"]
    assert 3.0 < ratio < 5.0, f"expected roughly 4x, got {ratio:.1f}x"


def test_asking_for_the_positive_does_not_also_build_the_mold(client, auth_headers, seeded_terrain, monkeypatch):
    body = create_design(client, auth_headers).json()
    seen = {}
    real = engine.write_models

    def record(T, dx, dy, s, outdir, name, log=print):
        seen["mode"] = s.mode
        return real(T, dx, dy, s, outdir, name, log)

    monkeypatch.setattr(engine, "write_models", record)
    client.get(f"/api/v1/mold-designer/designs/{body['id']}/files/mold", headers=auth_headers)
    assert seen["mode"] == "mold"


def test_an_unknown_print_quality_is_refused_by_name(client, auth_headers, seeded_terrain):
    body = create_design(client, auth_headers).json()
    resp = client.get(
        f"/api/v1/mold-designer/designs/{body['id']}/files/positive",
        params={"quality": "ultrafine"}, headers=auth_headers,
    )
    assert resp.status_code == 400
    assert "ultrafine" in resp.json()["detail"]


def test_deleting_removes_the_preview_but_keeps_the_elevation_tile(
    client, auth_headers, seeded_terrain
):
    """The tile is shared by area and costs ~9 MB; another design may want it."""
    body = create_design(client, auth_headers).json()
    store = storage.get_object_store()
    preview_key = f"molds/{body['id']}/preview.png"
    assert store.exists(preview_key)

    resp = client.delete(f"/api/v1/mold-designer/designs/{body['id']}", headers=auth_headers)
    assert resp.status_code == 204
    assert not store.exists(preview_key)
    assert store.exists(mold_service._dem_key(BBOX))
    assert client.get("/api/v1/mold-designer/designs", headers=auth_headers).json() == []


def test_a_missing_design_is_a_404(client, auth_headers):
    resp = client.get(f"/api/v1/mold-designer/designs/{uuid.uuid4()}", headers=auth_headers)
    assert resp.status_code == 404


# ------------------------------------------------------------ area validation

@pytest.mark.parametrize(
    "payload,because",
    [
        ({"settings": {}}, "neither a place nor a box"),
        ({"place": "Monterey", "miles": 25, "bbox": BBOX, "settings": {}}, "both"),
        ({"place": "Monterey", "settings": {}}, "a place with no width"),
        ({"bbox": [10, 10, 5, 20], "settings": {}}, "east west of west"),
        ({"bbox": [10, 20, 15, 10], "settings": {}}, "north below south"),
        ({"bbox": [-200, 10, 15, 20], "settings": {}}, "out of range"),
    ],
)
def test_the_area_must_be_one_usable_source(client, auth_headers, payload, because):
    resp = client.post("/api/v1/mold-designer/preview", json=payload, headers=auth_headers)
    assert resp.status_code == 422, f"{because}: {resp.status_code}"


# ---------------------------------------------------------------------- auth

@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/v1/mold-designer/options"),
        ("post", "/api/v1/mold-designer/preview"),
        ("post", "/api/v1/mold-designer/designs"),
        ("get", "/api/v1/mold-designer/designs"),
        ("get", f"/api/v1/mold-designer/designs/{uuid.uuid4()}"),
        ("get", f"/api/v1/mold-designer/designs/{uuid.uuid4()}/preview"),
        ("get", f"/api/v1/mold-designer/designs/{uuid.uuid4()}/files/positive"),
        ("delete", f"/api/v1/mold-designer/designs/{uuid.uuid4()}"),
    ],
)
def test_every_endpoint_needs_a_token(client, method, path):
    kwargs = {} if method in ("get", "delete") else {"json": {}}
    resp = getattr(client, method)(path, **kwargs)
    assert resp.status_code in (401, 403), f"{method} {path} -> {resp.status_code}"


# ------------------------------------------------------------------- options

def test_options_carries_the_required_attribution(client, auth_headers):
    """Nominatim's usage policy requires it; NOAA credit is expected practice."""
    body = client.get("/api/v1/mold-designer/options", headers=auth_headers).json()
    joined = " ".join(body["attribution"])
    assert "OpenStreetMap" in joined
    assert "NOAA" in joined
    assert body["default_resolution"] in body["resolutions"]


def test_preview_returns_a_png_and_a_json_safe_info(client, auth_headers, seeded_terrain):
    """info carries two numpy grids and numpy scalars; neither is serializable."""
    resp = client.post(
        "/api/v1/mold-designer/preview",
        json={"bbox": BBOX, "settings": {"size_mm": 25, "style": "stylized"}},
        headers=auth_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert base64.b64decode(body["png_base64"])[:8] == b"\x89PNG\r\n\x1a\n"
    assert "water" not in body["info"] and "inside" not in body["info"]
    assert body["info"]["depth_mm"] > 0
    assert all(v is None or isinstance(v, float) for v in body["info"].values())
    assert all(v is None or math.isfinite(v) for v in body["info"].values())
