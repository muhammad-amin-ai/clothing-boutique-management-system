from datetime import UTC, datetime, time
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.catalog import ProductVariant
from app.models.customer import Customer
from app.models.inventory import StockMovement, StockMovementType
from app.models.sale import Sale, SaleItem, SaleStatus
from app.schemas.sales import SaleCreate
from app.services import audit as audit_service

MONEY_QUANTUM = Decimal("0.01")
INBOUND_TYPES = (
    StockMovementType.OPENING_STOCK,
    StockMovementType.PURCHASE,
    StockMovementType.SALE_RETURN,
    StockMovementType.ADJUSTMENT_IN,
)


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _sale_query():
    return select(Sale).options(
        selectinload(Sale.customer),
        selectinload(Sale.items).selectinload(SaleItem.variant).selectinload(ProductVariant.product),
    )


def get_sale(db: Session, sale_id: int) -> Sale:
    sale = db.scalar(_sale_query().where(Sale.id == sale_id))
    if sale is None:
        raise NotFoundError("Sale not found.")
    return sale


def list_sales(
    db: Session, customer_id: int | None, search: str | None, limit: int, offset: int
) -> tuple[list[Sale], int]:
    statement = _sale_query().order_by(Sale.sale_date.desc(), Sale.id.desc()).join(Sale.customer)
    count_statement = select(func.count(Sale.id)).join(Sale.customer)
    filters = [Sale.status == SaleStatus.POSTED]
    if customer_id is not None:
        filters.append(Sale.customer_id == customer_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(or_(Sale.sale_number.ilike(pattern), Customer.name.ilike(pattern)))
    statement = statement.where(*filters)
    count_statement = count_statement.where(*filters)
    total = int(db.scalar(count_statement) or 0)
    return list(db.scalars(statement.offset(offset).limit(limit)).unique().all()), total


def _stock_by_variant(db: Session, variant_ids: list[int]) -> dict[int, int]:
    if not variant_ids:
        return {}
    rows = db.execute(
        select(
            StockMovement.variant_id,
            func.coalesce(
                func.sum(
                    case(
                        (StockMovement.movement_type.in_(INBOUND_TYPES), StockMovement.quantity),
                        else_=-StockMovement.quantity,
                    )
                ),
                0,
            ),
        )
        .where(StockMovement.variant_id.in_(variant_ids))
        .group_by(StockMovement.variant_id)
    )
    return {variant_id: int(stock or 0) for variant_id, stock in rows}


def create_sale(db: Session, request: SaleCreate, created_by_id: int) -> Sale:
    if len({item.variant_id for item in request.items}) != len(request.items):
        raise BusinessRuleError("Each product variant can appear only once in a sale.")

    customer = db.get(Customer, request.customer_id)
    if customer is None:
        raise NotFoundError("Customer not found.")
    if not customer.is_active:
        raise BusinessRuleError("Sales require an active customer.")

    variant_ids = sorted(item.variant_id for item in request.items)
    variants = {
        variant.id: variant
        for variant in db.scalars(
            select(ProductVariant)
            .where(ProductVariant.id.in_(variant_ids))
            .order_by(ProductVariant.id)
            .with_for_update()
        ).all()
    }
    missing_ids = [variant_id for variant_id in variant_ids if variant_id not in variants]
    if missing_ids:
        raise NotFoundError(f"Product variant {missing_ids[0]} not found.")
    stock_by_variant = _stock_by_variant(db, variant_ids)

    sale_date = datetime.combine(request.sale_date, time.min).replace(tzinfo=UTC).replace(tzinfo=None)
    line_values: list[dict[str, Decimal | int]] = []
    subtotal = Decimal("0.00")
    discount_total = Decimal("0.00")

    for item_request in request.items:
        variant = variants[item_request.variant_id]
        if not variant.is_active:
            raise BusinessRuleError(f"Product variant {variant.sku} is inactive.")
        stock_before = stock_by_variant.get(variant.id, 0)
        if stock_before < item_request.quantity:
            raise BusinessRuleError(f"Insufficient stock for {variant.sku}. Available quantity is {stock_before}.")
        unit_price = _money(item_request.unit_price if item_request.unit_price is not None else variant.selling_price)
        line_subtotal = _money(unit_price * item_request.quantity)
        discount_amount = _money(item_request.discount_amount)
        if discount_amount > line_subtotal:
            raise BusinessRuleError(f"Discount cannot exceed the line subtotal for {variant.sku}.")
        line_total = _money(line_subtotal - discount_amount)
        subtotal += line_subtotal
        discount_total += discount_amount
        line_values.append(
            {
                "variant": variant,
                "quantity": item_request.quantity,
                "unit_price": unit_price,
                "discount_amount": discount_amount,
                "line_subtotal": line_subtotal,
                "line_total": line_total,
                "cost_snapshot": _money(variant.average_cost or Decimal("0.00")),
            }
        )

    subtotal = _money(subtotal)
    discount_total = _money(discount_total)
    sale = Sale(
        customer_id=customer.id,
        sale_number=request.sale_number.strip().upper(),
        sale_date=sale_date,
        status=SaleStatus.POSTED,
        subtotal=subtotal,
        discount_total=discount_total,
        total_amount=_money(subtotal - discount_total),
        notes=request.notes,
        created_by_id=created_by_id,
        posted_by_id=created_by_id,
        posted_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(sale)
    db.flush()

    for values in line_values:
        variant = values["variant"]
        sale_item = SaleItem(
            sale_id=sale.id,
            variant_id=variant.id,
            quantity=values["quantity"],
            unit_price=values["unit_price"],
            discount_amount=values["discount_amount"],
            line_subtotal=values["line_subtotal"],
            line_total=values["line_total"],
            cost_snapshot=values["cost_snapshot"],
        )
        db.add(sale_item)
        db.flush()
        db.add(
            StockMovement(
                variant_id=variant.id,
                movement_type=StockMovementType.SALE,
                quantity=values["quantity"],
                unit_cost=values["cost_snapshot"],
                reference_type="sale",
                reference_id=sale.sale_number,
                notes=f"Sale {sale.sale_number}",
                created_by_id=created_by_id,
                created_at=datetime.now(UTC).replace(tzinfo=None),
                sale_id=sale.id,
                sale_item_id=sale_item.id,
            )
        )

    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="sale.posted",
        entity_type="sale",
        entity_id=sale.id,
        details={
            "sale_number": sale.sale_number,
            "customer_id": sale.customer_id,
            "total_amount": sale.total_amount,
            "item_count": len(request.items),
        },
    )
    db.commit()
    return get_sale(db, sale.id)


def sale_read(sale: Sale) -> dict:
    return {
        "id": sale.id,
        "customer_id": sale.customer_id,
        "customer_name": sale.customer.name,
        "customer_is_walk_in": sale.customer.is_walk_in,
        "sale_number": sale.sale_number,
        "sale_date": sale.sale_date,
        "status": sale.status.value,
        "subtotal": sale.subtotal,
        "discount_total": sale.discount_total,
        "total_amount": sale.total_amount,
        "notes": sale.notes,
        "created_by_id": sale.created_by_id,
        "posted_by_id": sale.posted_by_id,
        "posted_at": sale.posted_at,
        "created_at": sale.created_at,
        "updated_at": sale.updated_at,
        "items": [
            {
                "id": item.id,
                "variant_id": item.variant_id,
                "product_name": item.variant.product.name,
                "sku": item.variant.sku,
                "size": item.variant.size,
                "color": item.variant.color,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_amount": item.discount_amount,
                "line_subtotal": item.line_subtotal,
                "line_total": item.line_total,
                "cost_snapshot": item.cost_snapshot,
            }
            for item in sale.items
        ],
    }
