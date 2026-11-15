from collections.abc import Sequence
from datetime import UTC, datetime, time
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.catalog import ProductVariant
from app.models.inventory import StockMovement, StockMovementType
from app.models.purchase import Purchase, PurchaseItem, PurchaseStatus
from app.models.supplier import Supplier
from app.schemas.purchasing import PurchaseCreate, SupplierCreate, SupplierUpdate
from app.services import audit as audit_service

MONEY_QUANTUM = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _supplier_or_404(db: Session, supplier_id: int) -> Supplier:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise NotFoundError("Supplier not found.")
    return supplier


def list_suppliers(db: Session, include_inactive: bool = False) -> Sequence[Supplier]:
    statement = select(Supplier).order_by(Supplier.name, Supplier.id)
    if not include_inactive:
        statement = statement.where(Supplier.is_active.is_(True))
    return db.scalars(statement).all()


def create_supplier(db: Session, request: SupplierCreate) -> Supplier:
    normalized_name = request.name.strip()
    duplicate = db.scalar(select(Supplier).where(func.lower(Supplier.name) == normalized_name.lower()))
    if duplicate:
        raise ConflictError("Supplier already exists.")
    supplier = Supplier(**request.model_dump())
    supplier.name = normalized_name
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


def update_supplier(db: Session, supplier_id: int, request: SupplierUpdate) -> Supplier:
    supplier = _supplier_or_404(db, supplier_id)
    normalized_name = request.name.strip()
    duplicate = db.scalar(
        select(Supplier).where(Supplier.id != supplier_id, func.lower(Supplier.name) == normalized_name.lower())
    )
    if duplicate:
        raise ConflictError("Supplier already exists.")
    for field, value in request.model_dump().items():
        setattr(supplier, field, value)
    supplier.name = normalized_name
    db.commit()
    db.refresh(supplier)
    return supplier


def get_supplier(db: Session, supplier_id: int) -> Supplier:
    return _supplier_or_404(db, supplier_id)


def _purchase_query():
    return select(Purchase).options(
        selectinload(Purchase.supplier),
        selectinload(Purchase.items).selectinload(PurchaseItem.variant).selectinload(ProductVariant.product),
    )


def _purchase_or_404(db: Session, purchase_id: int) -> Purchase:
    purchase = db.scalar(_purchase_query().where(Purchase.id == purchase_id))
    if purchase is None:
        raise NotFoundError("Purchase not found.")
    return purchase


def get_purchase(db: Session, purchase_id: int) -> Purchase:
    return _purchase_or_404(db, purchase_id)


def _purchase_item_read(item: PurchaseItem) -> dict:
    return {
        "id": item.id,
        "variant_id": item.variant_id,
        "product_name": item.variant.product.name,
        "sku": item.variant.sku,
        "size": item.variant.size,
        "color": item.variant.color,
        "quantity": item.quantity,
        "unit_cost": item.unit_cost,
        "line_total": item.line_total,
    }


def purchase_read(purchase: Purchase) -> dict:
    return {
        "id": purchase.id,
        "supplier_id": purchase.supplier_id,
        "supplier_name": purchase.supplier.name,
        "purchase_number": purchase.purchase_number,
        "purchase_date": purchase.purchase_date,
        "status": purchase.status.value,
        "subtotal": purchase.subtotal,
        "total_amount": purchase.total_amount,
        "notes": purchase.notes,
        "created_by_id": purchase.created_by_id,
        "posted_by_id": purchase.posted_by_id,
        "posted_at": purchase.posted_at,
        "created_at": purchase.created_at,
        "updated_at": purchase.updated_at,
        "items": [_purchase_item_read(item) for item in purchase.items],
    }


def list_purchases(
    db: Session, supplier_id: int | None, search: str | None, limit: int, offset: int
) -> tuple[list[Purchase], int]:
    statement = _purchase_query().order_by(Purchase.purchase_date.desc(), Purchase.id.desc())
    count_statement = select(func.count(Purchase.id))
    filters = []
    if supplier_id is not None:
        filters.append(Purchase.supplier_id == supplier_id)
    if search:
        filters.append(Purchase.purchase_number.ilike(f"%{search.strip()}%"))
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = int(db.scalar(count_statement) or 0)
    return list(db.scalars(statement.offset(offset).limit(limit)).all()), total


def create_purchase(db: Session, request: PurchaseCreate, created_by_id: int) -> Purchase:
    supplier = _supplier_or_404(db, request.supplier_id)
    if not supplier.is_active:
        raise BusinessRuleError("Purchases require an active supplier.")
    purchase_number = request.purchase_number.strip().upper()
    if db.scalar(select(Purchase).where(Purchase.purchase_number == purchase_number)):
        raise ConflictError("Purchase number already exists.")

    variants: dict[int, ProductVariant] = {}
    for item in request.items:
        variant = db.scalar(select(ProductVariant).where(ProductVariant.id == item.variant_id).with_for_update())
        if variant is None:
            raise NotFoundError(f"Product variant {item.variant_id} not found.")
        if not variant.is_active:
            raise BusinessRuleError(f"Product variant {variant.sku} is inactive.")
        variants[item.variant_id] = variant

    purchase_date = datetime.combine(request.purchase_date, time.min).replace(tzinfo=UTC).replace(tzinfo=None)
    subtotal = _money(sum((item.unit_cost * item.quantity for item in request.items), Decimal("0.00")))
    purchase = Purchase(
        supplier_id=supplier.id,
        purchase_number=purchase_number,
        purchase_date=purchase_date,
        status=PurchaseStatus.POSTED,
        subtotal=subtotal,
        total_amount=subtotal,
        notes=request.notes,
        created_by_id=created_by_id,
        posted_by_id=created_by_id,
        posted_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(purchase)
    db.flush()

    for item_request in request.items:
        variant = variants[item_request.variant_id]
        stock_before = db.scalar(
            select(
                func.coalesce(
                    func.sum(
                        # Inbound movement types are represented by a CASE expression below.
                        case(
                            (
                                StockMovement.movement_type.in_(
                                    (
                                        StockMovementType.OPENING_STOCK,
                                        StockMovementType.PURCHASE,
                                        StockMovementType.SALE_RETURN,
                                        StockMovementType.ADJUSTMENT_IN,
                                    )
                                ),
                                StockMovement.quantity,
                            ),
                            else_=-StockMovement.quantity,
                        )
                    ),
                    0,
                )
            ).where(StockMovement.variant_id == variant.id)
        )
        stock_before = int(stock_before or 0)
        existing_value = Decimal(stock_before) * (variant.average_cost or Decimal("0.00"))
        received_value = Decimal(item_request.quantity) * item_request.unit_cost
        variant.average_cost = _money((existing_value + received_value) / Decimal(stock_before + item_request.quantity))
        line_total = _money(item_request.unit_cost * item_request.quantity)
        purchase_item = PurchaseItem(
            purchase_id=purchase.id,
            variant_id=variant.id,
            quantity=item_request.quantity,
            unit_cost=item_request.unit_cost,
            line_total=line_total,
        )
        db.add(purchase_item)
        db.flush()
        db.add(
            StockMovement(
                variant_id=variant.id,
                movement_type=StockMovementType.PURCHASE,
                quantity=item_request.quantity,
                unit_cost=item_request.unit_cost,
                reference_type="purchase",
                reference_id=purchase.purchase_number,
                purchase_id=purchase.id,
                purchase_item_id=purchase_item.id,
                created_by_id=created_by_id,
                created_at=datetime.now(UTC).replace(tzinfo=None),
            )
        )

    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="purchase.posted",
        entity_type="purchase",
        entity_id=purchase.id,
        details={
            "purchase_number": purchase.purchase_number,
            "supplier_id": purchase.supplier_id,
            "total_amount": purchase.total_amount,
            "item_count": len(request.items),
        },
    )
    db.commit()
    return _purchase_or_404(db, purchase.id)
