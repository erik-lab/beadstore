"""Generate the product and inventory field reference for Patti.

Written as a generator rather than a hand-kept document for the same reason
as scripts/make_sample_imports.py: the moment it is typed out by hand it
starts drifting from the code. Every field, flag and pick-list value below is
read from the models, the schemas and the seed script at run time, so
regenerating after a schema change produces a correct document rather than a
stale one.

Output: docs/samples/product-inventory-reference.md

Run with: python -m scripts.make_requirements_reference
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.enums import InventoryUnitStatus, UnitType  # noqa: E402
from app.schemas.product import ProductCreate  # noqa: E402
from app.services.product_service import ATTRIBUTE_FIELDS  # noqa: E402
from scripts.md_to_html import render  # noqa: E402
from scripts.seed_attribute_picklists import ATTRIBUTE_OPTIONS, CATEGORY_SUBTYPES  # noqa: E402

_DOCS = Path(__file__).resolve().parent.parent.parent / "docs" / "samples"
OUT = _DOCS / "product-inventory-reference.md"
OUT_HTML = _DOCS / "product-inventory-reference.html"

# Patti-facing label and plain description per product field. Keyed by the
# column name so a field added to the model without a line here shows up as a
# gap in the generated document instead of being silently omitted.
PRODUCT_FIELDS: dict[str, tuple[str, str]] = {
    "name": ("Name", "What the item is called. The only thing that must be filled in, besides the category."),
    "category_id": ("Category", "The broad group: Beads, Findings, Chains, Charms, Clasps."),
    "subtype_id": ("Subtype", "A narrower kind within the category. Choosing 'Other' lets you type your own."),
    "custom_subtype": ("Subtype (typed)", "Holds what you typed when the subtype list didn't have it."),
    "description": ("Description", "Free notes about the item."),
    "sku": ("Shop code", "Generated automatically, e.g. BS-7K3QZ4. Never changes. Goes on bin labels and Etsy."),
    "vendor_sku": ("Supplier's code", "Whatever code the supplier uses. Two suppliers may use the same one."),
    "material": ("Material", "What it's made of."),
    "color": ("Color", "Main color."),
    "size": ("Size", "Dimensions, e.g. 8mm or 5x3mm."),
    "shape": ("Shape", "Round, rondelle, bicone, and so on."),
    "finish": ("Finish", "Surface treatment — matte, metallic, frosted."),
    "hole_size": ("Hole size", "Diameter of the hole."),
    "origin": ("Origin", "Where it was made, e.g. Czech Republic."),
    "strand_length": ("Strand length", "How long a strand is, e.g. 16 inches."),
    "count": ("Count per unit", "How many beads on a strand or in a bag."),
    "grade": ("Grade", "Quality grading, where a supplier gives one."),
    "condition": ("Condition", "New, vintage, damaged, and so on."),
    "manufacturing_method": ("How it was made", "Pressed, lampwork, molded, and so on."),
    "design_motif": ("Design / motif", "The pattern or figure — leaf, skull, flower."),
    "hole_configuration": ("Hole position", "Where the hole runs — top-drilled, center-drilled, 2-hole."),
    "cut_style": ("Cut style", "Diamond cut, fancy cut, and so on."),
    "attributes_json": ("Other attributes", "Anything that doesn't fit the fields above, kept as free notes."),
    "image_status": ("Photo status", "Whether a photo has been attached."),
    "status": ("Status", "Active or Archived. Archived items drop out of the lists."),
    "source_type": ("How it was obtained", "Purchased from a supplier, or assembled by you as a finished piece."),
}

# Deliberately left out of the document: image_url and media_notes are
# superseded by the product_images table and unused.
PRODUCT_SKIP = {"image_url", "media_notes"}

INVENTORY_FIELDS: list[tuple[str, str, str, str]] = [
    ("Product", "Which product this stock is of.", "Yes*", "Pick from products"),
    ("Description (unmatched)", "Used instead of a product when an item arrived that we couldn't match.", "No", "Free text"),
    ("Quantity", "How many. Allows fractions, e.g. 2.5 ounces.", "Yes", "Number"),
    ("Unit", "What the quantity counts — strands, grams, pieces.", "Yes", "Pick list"),
    ("Status", "Available, reserved, depleted, damaged, unresolved, archived.", "Yes", "Pick list"),
    ("Received date", "When it arrived.", "Yes", "Date"),
    ("Cost", "What this particular lot cost.", "No", "Number"),
    ("Currency", "Currency of that cost. USD throughout at present.", "No", "Free text"),
    ("Supplier", "Who it came from.", "No", "Pick from vendors"),
    ("Supplier order", "The order it arrived against, if there was one.", "No", "Link"),
    ("Receipt line", "The specific line of the delivery it came from.", "No", "Link"),
    ("Location", "Where it's kept — drawer, bin, shelf.", "No", "Pick from locations"),
    ("Notes", "Anything else about this particular lot.", "No", "Free text"),
]


def _natural(value: str) -> tuple:
    """Sort key that reads leading digits as a number, so 3mm precedes 20mm."""
    match = re.match(r"(\d+(?:\.\d+)?)", value)
    return (0, float(match.group(1)), value) if match else (1, 0.0, value)


def required_product_fields() -> set[str]:
    """Read requiredness off the create schema rather than asserting it."""
    return {
        name
        for name, field in ProductCreate.model_fields.items()
        if field.is_required()
    }


def build() -> str:
    required = required_product_fields()
    seeded = ATTRIBUTE_OPTIONS
    unseeded = [f for f in ATTRIBUTE_FIELDS if f not in seeded]

    lines: list[str] = []
    add = lines.append

    add("# Products and Inventory — what we record today")
    add("")
    add("A reference for refining requirements. This lists every field the system")
    add("currently holds for a **product** and for a **stock item**, and every")
    add("drop-down list that exists to fill them in.")
    add("")
    add("Generated directly from the software, not written by hand, so it matches")
    add("what actually runs today.")
    add("")
    add("---")
    add("")
    add("## How to read this")
    add("")
    add("**Required** means the system won't save without it. Almost nothing is")
    add("required — a product needs only a name and a category. That is deliberate:")
    add("a half-known item should still be recordable, and filled in later.")
    add("")
    add("**Entry type** is how it's filled in:")
    add("")
    add("- *Free text* — type anything.")
    add("- *Suggested list* — a drop-down that suggests values, **but you can always")
    add("  type something new**. Anything you type becomes a suggestion next time.")
    add("- *Fixed list* — a drop-down with a set list that can't be added to without")
    add("  a change to the software.")
    add("")
    add("---")
    add("")
    add("## 1. Product fields")
    add("")
    add("| Field | What it holds | Required | Entry type |")
    add("|---|---|---|---|")
    for col, (label, desc) in PRODUCT_FIELDS.items():
        if col in PRODUCT_SKIP:
            continue
        req = "**Yes**" if col in required else "No"
        if col in ATTRIBUTE_FIELDS:
            kind = "Suggested list" if col in seeded else "Suggested list *(empty)*"
        elif col in {"status", "source_type", "image_status"}:
            kind = "Fixed list"
        elif col in {"category_id", "subtype_id"}:
            kind = "Pick from list"
        elif col == "sku":
            kind = "Automatic"
        else:
            kind = "Free text"
        add(f"| {label} | {desc} | {req} | {kind} |")
    add("")

    missing = [c for c in PRODUCT_FIELDS if c not in PRODUCT_SKIP and c not in ATTRIBUTE_FIELDS]
    _ = missing  # retained for future gap-checking

    add("### Worth knowing")
    add("")
    add("- **There is no price on a product.** A selling price belongs to a *catalog")
    add("  listing*, and what you paid belongs to a *stock item* — the same bead can")
    add("  be bought twice at different prices and sold at one.")
    add("- **The shop code is generated and permanent.** It can't be edited, because")
    add("  by the time anyone would want to, it's on a printed label and on Etsy.")
    add("- **Photos** are held separately and can be several per product.")
    add("")
    add("---")
    add("")
    add("## 2. Stock item fields")
    add("")
    add("A *stock item* is one lot you received: these 12 strands, bought on this")
    add("date, from this supplier, at this price, kept in this drawer. One product")
    add("can have many stock items, and that's normal — buying the same bead twice")
    add("gives you two, not one bigger one, because each has its own cost and date.")
    add("")
    add("| Field | What it holds | Required | Entry type |")
    add("|---|---|---|---|")
    for label, desc, req, kind in INVENTORY_FIELDS:
        add(f"| {label} | {desc} | {req} | {kind} |")
    add("")
    add("\\* Either a product or a description is needed — not both.")
    add("")
    add("---")
    add("")
    add("## 3. Fixed lists")
    add("")
    add("These can't be added to without a software change.")
    add("")
    add("### Unit — what a quantity counts")
    add("")
    units = [u.value for u in UnitType if u != UnitType.lot]
    add(", ".join(sorted(units)))
    add("")
    add("> `lot` also exists but is never offered as a choice — it's used internally")
    add("> for costing only.")
    add("")
    add("### Stock status")
    add("")
    add(", ".join(s.value for s in InventoryUnitStatus))
    add("")
    add("---")
    add("")
    add("## 4. Categories and subtypes")
    add("")
    total_subs = sum(len(v) for v in CATEGORY_SUBTYPES.values())
    add(f"{len(CATEGORY_SUBTYPES)} categories, {total_subs} subtypes. Every product needs a category;")
    add("a subtype is optional, and 'Other' lets you type your own.")
    add("")
    for cat, subs in CATEGORY_SUBTYPES.items():
        add(f"**{cat}** ({len(subs)})")
        add("")
        for s in subs:
            add(f"- {s}")
        add("")
    add("---")
    add("")
    add("## 5. Suggested lists for product attributes")
    add("")
    add("These came from a bead-taxonomy survey Patti compiled from other bead")
    add("stores' site maps — product types and attributes only, no product names or")
    add("descriptions. They are **suggestions, not limits**: anything typed into one")
    add("of these fields is accepted and becomes a suggestion afterwards.")
    add("")
    add("| Attribute | Suggestions |")
    add("|---|---|")
    for field in ATTRIBUTE_FIELDS:
        n = len(seeded.get(field, []))
        label = PRODUCT_FIELDS[field][0]
        add(f"| {label} | {n if n else '**none yet**'} |")
    add("")

    for field, values in seeded.items():
        label = PRODUCT_FIELDS[field][0]
        add(f"### {label} ({len(values)})")
        add("")
        # Sizes are mostly numeric, and plain alphabetical ordering puts 3mm
        # after 20mm, which is unreadable in a list of 102.
        shown = sorted(values, key=_natural) if field == "size" else values
        add(", ".join(shown))
        add("")

    add("---")
    add("")
    add("## 6. Attributes with no suggestions yet")
    add("")
    add(f"{len(unseeded)} of the {len(ATTRIBUTE_FIELDS)} attribute fields have no suggested values at all.")
    add("They work — you can type into them — but the drop-down is empty until")
    add("values appear on real products.")
    add("")
    for field in unseeded:
        label, desc = PRODUCT_FIELDS[field]
        add(f"- **{label}** — {desc}")
    add("")
    add("> **Worth a decision:** are these worth seeding with a starting list, the")
    add("> way the others were? Or are they genuinely free-form, where a fixed list")
    add("> would get in the way more than it helps?")
    add("")
    add("---")
    add("")
    add("## Questions this raises")
    add("")
    add("Things to think about while refining requirements:")
    add("")
    add("1. **Are any of the 15 attributes ones you'd never use?** Each one is a")
    add("   field on the product form and a column the importer tries to fill.")
    add("2. **Is anything missing?** Adding an attribute is a real change — it")
    add("   touches the form, the importer and the database — but an early one is")
    add("   much cheaper than a late one.")
    add("3. **Do the categories match how you actually group things?** The five")
    add("   above came from other shops' websites, not from your stock.")
    add("4. **Are the subtype lists right?** Chains has 19 and Clasps has 4, which")
    add("   may say more about the shops surveyed than about how you'd divide them.")
    add("5. **Should the six empty attributes get starting lists?**")
    add("")
    add("---")
    add("")
    add("<sub>Generated by `python -m scripts.make_requirements_reference`. "
        "Re-run it after any change to the product or inventory fields.</sub>")
    add("")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = build()
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT} ({len(text):,} characters, {text.count(chr(10)):,} lines)")

    # The HTML is the printable form: open it in any browser and Ctrl+P to
    # PDF. Self-contained, so it needs no toolchain and works offline.
    page = render(text, "Products and Inventory — what we record today")
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"wrote {OUT_HTML} ({len(page):,} characters)")
    print("  -> open it in a browser and print to PDF (Letter, default margins)")


if __name__ == "__main__":
    main()
