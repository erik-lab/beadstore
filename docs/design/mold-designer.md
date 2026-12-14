# Mold Designer

Patti picks a place; the app produces a 3D-printable topographic piece and a
casting mold for it. The maths came from the standalone `topo-mold` repository
and now lives at `backend/app/topomold/`. Two companion documents came with
it: [mold-engine-overview.md](mold-engine-overview.md) for what the engine
does, and [mold-engine-assumptions.md](mold-engine-assumptions.md) for why its
defaults are what they are. This document is only about the decisions made in
wrapping it as a web utility.

## Adopted, not vendored

The engine is ordinary app code here, not a pinned dependency. That was a
choice: a vendored copy of a repository that is still being changed elsewhere
is the worst case, because it drifts with nothing to detect the drift. One
copy, one history, no sync problem. The module header records where it came
from (commit `b7ba4ae`) so the lineage stays traceable.

The original repository keeps the first-version history and should be archived
rather than deleted.

## The one change made on arrival: the TIFF reader

`load_dem` used rasterio. rasterio reads everything, but ships GDAL inside its
wheels — **118 MB installed**, measured in this project's own virtualenv —
and the only thing the web app ever reads is a NOAA download: a plain
north-up float32 GeoTIFF in EPSG:4326. `tifffile` reads those in a few
hundred KB.

Verified rather than assumed, against a real NOAA tile of Monterey Bay
(1500×1000, −1667 m to +550 m):

- Both readers return **byte-identical pixels**.
- The `ModelTiepoint` and `ModelPixelScale` tags reproduce rasterio's bounds
  exactly.
- Whole-pipeline output — positive STL, mold STL and preview PNG — is
  **byte-identical** across three shape/style combinations.

rasterio is kept as a lazy optional import for a GeoTIFF a user brings
themselves, matching how `openpyxl`, `pillow-heif` and `boto3` are already
treated here. It is deliberately **not** in `requirements.txt`.

One behaviour inherited unchanged: a TIFF with no georeferencing falls through
to rasterio, which returns the identity matrix with a warning rather than an
error, so such a file yields a nonsense bounding box instead of a refusal. The
web app never takes a user GeoTIFF, so this only affects the CLI.

## Designs are recipes, not files

A saved design stores the resolved area, the full settings and the preview
PNG — about **100 KB**. The STLs are regenerated when they're downloaded.

The alternative was storing them, and the numbers are why it was rejected: at
0.1 mm a 50 mm round piece is 37.6 MB for the positive and 38.1 MB for the
mold, so **a dozen designs would fill a 1 GB bucket**. Regeneration costs
0.2–1.2 s.

Two consequences follow, and both are improvements:

- **Print quality is chosen at download time.** `res_mm` is not part of a
  saved design, so the same design serves a resin printer at 0.1 mm and an FDM
  one at 0.2 mm — about four times smaller. There was no need to decide which
  printer the shop would standardise on.
- **The elevation cache became load-bearing.** Without it every download would
  depend on NOAA being reachable at that moment. Cached tiles therefore go in
  the object store, not on Render's disposable filesystem, and are copied into
  a scratch directory because the engine wants a real path. That is affordable
  precisely because the STLs aren't stored.

### Measured, on real data

Peak RSS is per process, one piece per process, so these are that piece's cost
and not a high-water mark from earlier work.

| Piece | 0.1 mm | | 0.2 mm | |
| --- | --- | --- | --- | --- |
| | time | peak RSS | time | peak RSS |
| 25 mm rectangle | 0.2 s | 89 MB | 0.1 s | 77 MB |
| 40 mm rectangle | 0.5 s | 133 MB | 0.2 s | 78 MB |
| 50 mm rectangle | 0.8 s | 175 MB | 0.2 s | 89 MB |
| 50 mm oval | 0.9 s | 238 MB | 0.3 s | 109 MB |
| **50 mm round** | **1.2 s** | **266 MB** | 0.3 s | 115 MB |

File size scales with 1/res², so 0.2 mm is about four times smaller. **Memory
does not**: 266 MB → 115 MB is 2.3×, because roughly 70 MB is a fixed floor —
Python, numpy, and the 1500 px DEM, none of which shrink with the mesh.

## One job at a time

266 MB for the worst case, on an instance the whole app shares, is why
`mold_service` holds a lock across every engine run. A bounded wait rather
than an immediate refusal: this is a one-person tool, so queueing behind a
one-second render is kinder than being told to try again, and the cap stops a
wedged job blocking everything forever.

Downloads take the lock too, because with regeneration a download *is* a job.

## The resolved area, never the place name

`mold_jobs` stores a bounding box. It would have been easy to store
`"Monterey, California"` and re-geocode on download — and wrong, because
Nominatim's top answer can change. It currently returns Monterey **County**,
whose centre is inland, not the bay. A saved design quietly becoming a
different place months later would be a bad way to discover that.

Storing the box also removes geocoding from the download path entirely, which
keeps the tool comfortably inside Nominatim's one-request-per-second policy.

For the same reason the **complete** resolved settings are stored, not just
the fields Patti changed: an unset field must not pick up a new engine default
at download time.

## Greying out the fields that do nothing

The engine's settings include several that have no effect in certain
combinations — `sea_exag` outside the realistic style, the six stylized-only
fields, `land_exag` when depth fitting is on, `aspect` for a round piece. The
original desktop window greyed them out because its owner asked what they did
and the honest answer was "nothing, right now".

Those rules live in `mold_service._INERT_RULES`, server-side, and reach the
form through `GET /mold-designer/options` along with the field list, defaults
and limits — all derived from the `Settings` dataclass. A copy in the frontend
would drift from `Settings.check()`; a test asserts every engine field is
either editable or deliberately excluded, so a new setting can't be silently
missed.

Inert fields are dimmed and explain themselves, but stay editable. Disabling
them outright would hide what they're for, which was the original question.

The display *order* is stated rather than derived: sorting alphabetically put
"Piece size", "Shape" and "Style" in the middle of a jumble. This was only
obvious once the page was rendered.

## Attribution is required

Nominatim's usage policy requires an identifying User-Agent (the engine sends
one) and attribution where lookups appear; crediting NOAA NCEI for elevation
is expected practice. Both strings come from the API so the page can't quietly
lose them, and lookups happen on submit only — the policy forbids
autocomplete-as-you-type.

## What isn't built

- **No GeoTIFF upload.** It's the engine's third input and the only reason
  rasterio would be needed. Place names and coordinates cover everything NOAA
  has, which is the world.
- **No in-browser 3D view.** three.js `STLLoader` could show the mesh; a
  coarser preview would be needed to keep it light. The shaded PNG shows the
  finished piece — smoothing, terraces and outline — which is what the
  settings actually change.
- **No zip download.** The files are fetched one at a time. Two clicks.
- **Cached tiles are never swept.** A tile is ~9 MB, shared by area, and
  deleting a design deliberately leaves it: another design may want it. If the
  bucket ever needs tidying, `dem-cache/` is the prefix to look at.
- **Lakes, rivers and the antimeridian** are engine-level gaps, listed in
  [mold-engine-assumptions.md](mold-engine-assumptions.md).
