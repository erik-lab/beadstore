# ADR-0009: Avoid heavy dependencies; write the format instead

- **Date:** recorded 2026-12-29; applied repeatedly, sharpest in the Mold Designer
- **Status:** Accepted
- **Decided by:** Erik and the coding agent, case by case

## Context

Several features needed to read or write a binary format: STL meshes, PNG
images, GeoTIFF elevation data, PDF sample files. The obvious move each time
is a library.

The deployment target is a free-tier Render service with a build step that has
to succeed from a Windows laptop whose pip setup has already been a recurring
source of trouble (see the README's troubleshooting section — intercepted
HTTPS, stale pip, failed self-upgrades that exit 0).

## Decision

Write the format directly when it is a *subset* of the format that is needed,
and the subset is small and well-specified. Keep heavy libraries as **lazy
optional imports** where they add real breadth.

Concretely:
- STL and PNG writing: plain numpy and Python.
- NOAA GeoTIFF reading: `tifffile`, not `rasterio` — **118 MB saved,
  pixel-identical output**, because NOAA always serves a north-up float32
  GeoTIFF in EPSG:4326 and that is all that path needs.
- Sample PDF: hand-written one-page Courier PDF with a FlateDecode stream.
- `rasterio`, `openpyxl`, `pillow-heif`, `boto3`, `numpy`/`tifffile`: imported
  lazily, so a missing one breaks its feature and not the app.

## Rejected

| Option | Why not |
|---|---|
| `rasterio` for all GeoTIFF reading | Ships GDAL inside its wheel. 118 MB for one code path that only ever sees one well-known file shape. Kept as a lazy optional import for a GeoTIFF a user brings themselves. |
| A PDF library for three sample files | A dependency on the critical install path, to produce files that are checked in anyway. The hand-written generator is reviewable: each awkwardness in the sample is visible in the script. |
| A mesh library for STL | STL is ~80 bytes of header and a triangle list. |

## Consequences

The install stays small and the build stays fast, which matters more than
usual here because the install is the fragile step.

The cost is code that must be right without a library's test suite behind it.
This is paid for with tests that verify the output against a real reader —
the sample PDF was checked with `pdftotext -layout`, the tifffile path against
rasterio's bounds for pixel-identical output.

It also means a format edge case outside the subset is a bug, not a missing
feature. The mitigation is that each of these paths documents its assumptions
(`design/mold-engine-assumptions.md` lists 13).

## What would reverse this

Needing genuine breadth — arbitrary user-supplied GeoTIFFs in any projection,
or real PDF generation with layout. At that point the library is doing work
that is not worth reimplementing, and the lazy-import pattern is already the
place to put it.
