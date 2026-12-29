import uuid

from fastapi import HTTPException, status
from sqlalchemy import Column, or_
from sqlalchemy.orm import Session

from app.models.attribute_option import AttributeOption
from app.models.catalog_listing import CatalogListing
from app.models.enums import ActiveArchivedStatus
from app.models.inventory_unit import InventoryUnit
from app.models.product import Product
from app.models.purchase_order import PurchaseOrderLine
from app.models.receipt import ReceiptLine
from app.schemas.product import ProductCreate, ProductUpdate
from app.services import sku_service

# Optional attribute fields eligible for the "hybrid pick list" (type-ahead of
# previously used values, or type a new one). Whitelisted explicitly rather
# than accepting an arbitrary column name from the client.
ATTRIBUTE_FIELDS: dict[str, Column] = {
    "material": Product.material,
    "color": Product.color,
    "size": Product.size,
    "shape": Product.shape,
    "finish": Product.finish,
    "hole_size": Product.hole_size,
    "origin": Product.origin,
    "strand_length": Product.strand_length,
    "count": Product.count,
    "grade": Product.grade,
    "condition": Product.condition,
    "manufacturing_method": Product.manufacturing_method,
    "design_motif": Product.design_motif,
    "hole_configuration": Product.hole_configuration,
    "cut_style": Product.cut_style,
}


def get_attribute_options(db: Session, field: str) -> list[str]:
    column = ATTRIBUTE_FIELDS.get(field)
    if column is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown attribute field '{field}'")
    rows = db.query(column).filter(column.isnot(None), column != "").distinct().all()
    values = {value for (value,) in rows}
    seeded = db.query(AttributeOption.value).filter(AttributeOption.field == field).all()
    values.update(value for (value,) in seeded)
    return sorted(values)


def list_products(
    db: Session,
    search: str | None = None,
    category_id: uuid.UUID | None = None,
    subtype_id: uuid.UUID | None = None,
    status_filter: ActiveArchivedStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Product]:
    query = db.query(Product)
    if search:
        pattern = f"%{search}%"
        searchable_columns = [Product.name, Product.sku, Product.description, *ATTRIBUTE_FIELDS.values()]
        query = query.filter(or_(*(column.ilike(pattern) for column in searchable_columns)))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if subtype_id:
        query = query.filter(Product.subtype_id == subtype_id)
    if status_filter:
        query = query.filter(Product.status == status_filter)
    return query.order_by(Product.name).offset(offset).limit(limit).all()


def create_product(db: Session, payload: ProductCreate) -> Product:
    # Every product gets the shop's own code at birth, so there's never a
    # product that can't be labelled, scanned or pushed to Etsy.
    product = Product(**payload.model_dump(), sku=sku_service.generate_product_sku(db))
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_product_or_404(db: Session, product_id: uuid.UUID) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


def update_product(db: Session, product_id: uuid.UUID, payload: ProductUpdate) -> Product:
    product = get_product_or_404(db, product_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


def archive_product(db: Session, product_id: uuid.UUID) -> Product:
    product = get_product_or_404(db, product_id)
    product.status = ActiveArchivedStatus.archived
    db.commit()
    db.refresh(product)
    return product


def get_product_inventory_units(db: Session, product_id: uuid.UUID) -> list[InventoryUnit]:
    return db.query(InventoryUnit).filter(InventoryUnit.product_id == product_id).all()


def get_product_catalog_listings(db: Session, product_id: uuid.UUID) -> list[CatalogListing]:
    from app.services.catalog_service import attach_derived_availability_many

    listings = db.query(CatalogListing).filter(CatalogListing.product_id == product_id).all()
    return attach_derived_availability_many(db, listings)


def get_product_purchase_order_lines(db: Session, product_id: uuid.UUID) -> list[PurchaseOrderLine]:
    return (
        db.query(PurchaseOrderLine)
        .filter(PurchaseOrderLine.product_id == product_id)
        .order_by(PurchaseOrderLine.created_at.desc())
        .all()
    )


def get_product_receipt_lines(db: Session, product_id: uuid.UUID) -> list[ReceiptLine]:
    return (
        db.query(ReceiptLine)
        .filter(ReceiptLine.product_id == product_id)
        .order_by(ReceiptLine.created_at.desc())
        .all()
    )


# --------------------------------------------------------------------------
# Bulk delete
# --------------------------------------------------------------------------
#
# Archiving hides a product but keeps it, which is right for something Patti
# genuinely stopped stocking. It is not what you want after a test import: the
# junk is still there, and because the intake matcher only looks at *active*
# products, an archived leftover won't even absorb a re-import of the same
# item — it quietly becomes a second product instead. So deletion is a real
# delete, and the rule is narrow:
#
#   A product's own stock and photos go with it. Anything that is business
#   history — a sale, a finished piece, a catalog listing, a purchase order
#   line, a receipt line — blocks the delete, and archiving is offered instead.
#
# The blocked reasons are returned per product rather than failing the whole
# request, so selecting twelve rows and finding one of them is on an order
# deletes the other eleven and says why the twelfth stayed.

#: Each entry is (model, label), checked for rows pointing at the product.
_BLOCKING_REFERENCES: list[tuple[type, str]] = []


def _blocking_references() -> list[tuple[type, str]]:
    """Built lazily to keep this module's imports free of circular ones."""
    global _BLOCKING_REFERENCES
    if not _BLOCKING_REFERENCES:
        from app.models.piece_creation import PieceCreation
        from app.models.sale import SaleLine

        _BLOCKING_REFERENCES = [
            (SaleLine, "a sale"),
            (PieceCreation, "a finished piece"),
            (CatalogListing, "a catalog listing"),
            (PurchaseOrderLine, "a purchase order"),
            (ReceiptLine, "a receipt"),
        ]
    return _BLOCKING_REFERENCES


def _delete_blocked_reason(db: Session, product_id: uuid.UUID) -> str | None:
    """Why this product can't be deleted, or None if it can."""
    held_by = [
        label
        for model, label in _blocking_references()
        if db.query(model.id).filter(model.product_id == product_id).first() is not None
    ]
    if not held_by:
        return None
    return (
        f"It's referenced by {_join_with_and(held_by)}. Archive it instead to hide it "
        "without losing that history."
    )


def _join_with_and(labels: list[str]) -> str:
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + f" and {labels[-1]}"


def delete_products(db: Session, product_ids: list[uuid.UUID]) -> dict:
    """Delete products outright, along with their own inventory units and photos.

    Returns a per-product report: `deleted` ids, and `blocked` as
    {product id: reason}. Products that don't exist are reported as blocked
    rather than ignored, so a stale list in the browser doesn't silently
    under-report.
    """
    from app.models.inventory_intake import InventoryIntakeRow
    from app.models.product_image import ProductImage
    from app.services.image_service import StorageError, get_object_store

    deleted: list[uuid.UUID] = []
    blocked: dict[uuid.UUID, str] = {}
    storage_keys: list[str] = []

    for product_id in dict.fromkeys(product_ids):  # de-duplicate, keep order
        product = db.get(Product, product_id)
        if product is None:
            blocked[product_id] = "It no longer exists — the list may be out of date."
            continue

        reason = _delete_blocked_reason(db, product_id)
        if reason is not None:
            blocked[product_id] = reason
            continue

        # Keep the intake history, but stop it pointing at a product that is
        # about to vanish. Both columns are nullable for exactly this reason.
        db.query(InventoryIntakeRow).filter(
            InventoryIntakeRow.matched_product_id == product_id
        ).update({"matched_product_id": None}, synchronize_session=False)
        db.query(InventoryIntakeRow).filter(
            InventoryIntakeRow.created_product_id == product_id
        ).update({"created_product_id": None}, synchronize_session=False)

        images = db.query(ProductImage).filter(ProductImage.product_id == product_id).all()
        storage_keys += [image.storage_key for image in images]
        for image in images:
            db.delete(image)

        db.query(InventoryUnit).filter(InventoryUnit.product_id == product_id).delete(
            synchronize_session=False
        )

        db.delete(product)
        deleted.append(product_id)

    db.commit()

    # Storage is cleaned up after the rows are gone, matching image_service:
    # an orphaned object costs a little space, a row pointing at a deleted
    # file costs a broken page.
    for key in storage_keys:
        try:
            get_object_store().delete(key)
        except StorageError:
            pass

    return {"deleted": deleted, "blocked": blocked}
