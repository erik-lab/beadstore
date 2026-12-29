"""Generate the sample inventory sources under docs/samples/.

These exist so Import Inventory can be exercised against files that look like
the ones Patti actually has, instead of only the tidy two-row fixtures the unit
tests build in memory. The whole point of the AI parse pass is coping with
material that no column-mapping importer could read, so the samples are graded:
one clean, one deliberately messy, one that arrives as a scanned-looking PDF.

They are generated rather than committed as opaque binaries so the awkward bits
are reviewable — you can read below exactly which cruelty each file contains and
why. Regenerate with:

    python scripts/make_sample_imports.py

The PDF is written by hand. Text-only PDF is a small enough format that it isn't
worth a dependency (reportlab is ~10MB) for three sample files, and the same
reasoning already applies to the mold engine's STL and PNG writers.
"""
import csv
import io
import sys
import zlib
from pathlib import Path

SAMPLES = Path(__file__).resolve().parents[2] / "docs" / "samples"


# --------------------------------------------------------------------------
# 1. The clean one — should parse with no gaps at all
# --------------------------------------------------------------------------
CLEAN_ROWS = [
    ("Item", "Qty", "Unit", "Unit Price", "Vendor", "SKU", "Received"),
    ("8mm round Czech glass, matte black", "12", "strand", "3.75", "Fire Mountain Gems", "FMG-8841", "2026-11-18"),
    ("6mm bicone crystal, light sapphire", "8", "strand", "5.20", "Fire Mountain Gems", "FMG-2217", "2026-11-18"),
    ("5x3mm rondelle, crystal AB", "20", "strand", "3.50", "Fire Mountain Gems", "FMG-9043", "2026-11-18"),
    ("Sterling silver lobster clasp, 12mm", "25", "each", "1.15", "Rio Grande", "RG-55120", "2026-11-18"),
    ("Beading wire, 49 strand, 0.019in", "3", "spool", "18.40", "Rio Grande", "RG-33017", "2026-11-18"),
]


def write_clean_csv(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(CLEAN_ROWS)


# --------------------------------------------------------------------------
# 2. The messy one — what a hand-kept stock count really looks like
# --------------------------------------------------------------------------
# Each awkwardness here is one the parser is supposed to survive:
#   - a title row and a blank row before the headers, so row 1 isn't the header
#   - headers that don't say what they mean ("How many", "Cost")
#   - quantity and unit mashed into one cell ("3 strands", "a dozen")
#   - prices as text, with currency symbols and a "per strand" suffix
#   - one line holding two products
#   - a totals row that is not an inventory item
#   - a wholly empty column left over from an old layout
#   - a second sheet, which the extractor renders with its sheet name
MESSY_SHEET = [
    ["Studio stock count - Nov", None, None, None, None],
    [None, None, None, None, None],
    ["What it is", "How many", "", "Cost", "Notes"],
    ["czech rondelle 5x3 crystal ab", "5 strands", None, "$3.50 per strand", "fire mountain"],
    ["8mm matte black round", "a dozen", None, "3.75", None],
    ["seed beads 11/0 silver lined + 11/0 gold lined", "2 tubes each", None, "$4.10 ea", "split these two"],
    ["lobster clasps sterling 12mm", "25", None, "1.15", "bin 4"],
    ["memory wire bracelet dia", "1", None, "12.99", "nearly out"],
    ["6mm bicone lt sapphire", None, None, "$5.20", "need to count"],
    [None, None, None, None, None],
    ["TOTAL", "", None, "$186.42", "not an item"],
]

SECOND_SHEET = [
    ["Consignment - Marcy", None, None],
    ["item", "qty", "price"],
    ["turquoise nugget strand 16in", "4", "22.00"],
    ["copper wire 20ga", "2 spools", "8.75"],
]


def write_messy_xlsx(path: Path) -> None:
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Nov count"
    for row in MESSY_SHEET:
        sheet.append(row)

    second = workbook.create_sheet("Consignment")
    for row in SECOND_SHEET:
        second.append(row)

    workbook.save(path)


# --------------------------------------------------------------------------
# 3. The PDF — a supplier packing slip, which goes to the model as a document
# --------------------------------------------------------------------------
PACKING_SLIP = [
    "FIRE MOUNTAIN GEMS AND BEADS",
    "One Fire Mountain Way, Grants Pass, OR 97526",
    "",
    "PACKING SLIP",
    "",
    "Order no.  8841-22-A          Ship date  18 Nov 2026",
    "Ship to    Patti's Bead Studio",
    "",
    "Qty   Unit     Item                                      Code        Price",
    "------------------------------------------------------------------------",
    "12    strand   Czech glass round 8mm matte black         FMG-8841     3.75",
    "20    strand   Czech glass rondelle 5x3mm crystal AB     FMG-9043     3.50",
    " 8    strand   Crystal bicone 6mm light sapphire         FMG-2217     5.20",
    " 2    tube     Seed bead 11/0 silver lined               FMG-4410     4.10",
    " 1    card     Beading needles size 10, pack of 25       FMG-7702     2.95",
    "",
    "                                        Merchandise        168.40",
    "                                        Shipping            9.95",
    "                                        Total             178.35",
    "",
    "Backordered, to ship separately:",
    " 6    strand   Freshwater pearl potato 7mm white         FMG-5531     8.40",
]


def _pdf_escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def write_packing_slip_pdf(path: Path, lines: list[str]) -> None:
    """Write a one-page, text-only PDF using the built-in Courier face.

    Courier keeps the column layout above aligned, which is the point — a
    packing slip's meaning is partly in its columns.
    """
    leading = 13
    top = 760
    stream_parts = ["BT", "/F1 9 Tf", f"{leading} TL", f"72 {top} Td"]
    for line in lines:
        if line:
            stream_parts.append(f"({_pdf_escape(line)}) Tj")
        stream_parts.append("T*")
    stream_parts.append("ET")
    stream = zlib.compress("\n".join(stream_parts).encode("ascii"))

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")

    xref_at = out.tell()
    out.write(b"xref\n0 %d\n" % (len(objects) + 1))
    out.write(b"0000000000 65535 f \n")
    for offset in offsets:
        out.write(b"%010d 00000 n \n" % offset)
    out.write(
        b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objects) + 1, xref_at)
    )
    path.write_bytes(out.getvalue())


def main() -> int:
    SAMPLES.mkdir(parents=True, exist_ok=True)
    write_clean_csv(SAMPLES / "clean_order.csv")
    write_messy_xlsx(SAMPLES / "messy_stock_count.xlsx")
    write_packing_slip_pdf(SAMPLES / "packing_slip.pdf", PACKING_SLIP)
    for sample in sorted(SAMPLES.iterdir()):
        if sample.is_file():
            print(f"  {sample.name:28} {sample.stat().st_size:>7,} bytes")
    print(f"\nWritten to {SAMPLES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
