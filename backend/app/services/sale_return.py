from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.catalog import ProductVariant
from app.models.inventory import StockMovement, StockMovementType
from app.models.sale import Sale, SaleItem, SaleStatus
from app.models.sale_return import SaleReturn, SaleReturnItem
from app.schemas.sale_return import SaleReturnCreate
from app.services import audit as audit_service

MONEY_QUANTUM = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _generate_return_number(db: Session) -> str:
    today_prefix = f"RET-{datetime.now(UTC).strftime('%Y%m%d')}"
    last_return = db.scalar(
        select(SaleReturn.return_number)
        .where(SaleReturn.return_number.like(f"{today_prefix}-%"))
        .order_by(SaleReturn.id.desc())
        .limit(1)
    )
    if not last_return:
        return f"{today_prefix}-0001"
    try:
        suffix = int(last_return.split("-")[-1])
        return f"{today_prefix}-{suffix + 1:04d}"
    except (ValueError, IndexError):
        return f"{today_prefix}-0001"


def create_sale_return(db: Session, request: SaleReturnCreate, user_id: int) -> SaleReturn:
    sale = db.scalar(
        select(Sale)
        .options(
            selectinload(Sale.customer),
            selectinload(Sale.items).selectinload(SaleItem.variant).selectinload(ProductVariant.product),
            selectinload(Sale.returns).selectinload(SaleReturn.items),
        )
        .where(Sale.id == request.sale_id)
        .with_for_update()
    )
    if sale is None:
        raise NotFoundError("Sale not found.")
    if sale.status != SaleStatus.POSTED:
        raise BusinessRuleError("Returns can only be processed for posted sales.")

    # Calculate already returned quantities per sale_item_id
    already_returned: dict[int, int] = {}
    for ret in sale.returns:
        for r_item in ret.items:
            already_returned[r_item.sale_item_id] = already_returned.get(r_item.sale_item_id, 0) + r_item.quantity

    sale_items_map = {item.id: item for item in sale.items}

    return_number = _generate_return_number(db)
    now = datetime.now(UTC).replace(tzinfo=None)
    total_refund = Decimal("0.00")

    sale_return = SaleReturn(
        return_number=return_number,
        sale_id=sale.id,
        customer_id=sale.customer_id,
        return_date=now,
        reason=request.reason.strip(),
        total_refund_amount=Decimal("0.00"),
        refund_method=request.refund_method,
        notes=request.notes.strip() if request.notes else None,
        created_by_id=user_id,
        created_at=now,
    )
    db.add(sale_return)
    db.flush()

    for item_req in request.items:
        sale_item = sale_items_map.get(item_req.sale_item_id)
        if sale_item is None:
            raise BusinessRuleError(f"Sale item {item_req.sale_item_id} does not belong to this sale.")
        if sale_item.variant_id != item_req.variant_id:
            raise BusinessRuleError(f"Variant mismatch for sale item {item_req.sale_item_id}.")

        previous_qty = already_returned.get(sale_item.id, 0)
        remaining_qty = sale_item.quantity - previous_qty
        if item_req.quantity > remaining_qty:
            raise BusinessRuleError(
                f"Cannot return {item_req.quantity} units of {sale_item.variant.sku}. "
                f"Only {remaining_qty} units eligible for return."
            )

        refund_amt = _money(item_req.refund_amount)
        total_refund += refund_amt

        ret_item = SaleReturnItem(
            sale_return_id=sale_return.id,
            sale_item_id=sale_item.id,
            variant_id=sale_item.variant_id,
            quantity=item_req.quantity,
            unit_price=sale_item.unit_price,
            refund_amount=refund_amt,
            restock=item_req.restock,
        )
        db.add(ret_item)
        db.flush()

        if item_req.restock:
            # Re-enter inventory ledger with inbound SALE_RETURN
            movement = StockMovement(
                variant_id=sale_item.variant_id,
                sale_id=sale.id,
                sale_item_id=sale_item.id,
                movement_type=StockMovementType.SALE_RETURN,
                quantity=item_req.quantity,
                unit_cost=sale_item.cost_snapshot,
                reference_type="sale_return",
                reference_id=return_number,
                notes=f"Return {return_number}: {request.reason}",
                created_by_id=user_id,
                created_at=now,
            )
            db.add(movement)

    sale_return.total_refund_amount = total_refund

    audit_service.record(
        db,
        actor_user_id=user_id,
        action="sale_return.create",
        entity_type="sale_return",
        entity_id=sale_return.id,
        details={
            "return_number": return_number,
            "sale_id": sale.id,
            "sale_number": sale.sale_number,
            "total_refund": sale_return.total_refund_amount,
            "reason": sale_return.reason,
        },
    )

    db.commit()
    db.refresh(sale_return)
    return get_sale_return(db, sale_return.id)


def _return_query():
    return select(SaleReturn).options(
        selectinload(SaleReturn.customer),
        selectinload(SaleReturn.sale),
        selectinload(SaleReturn.items).selectinload(SaleReturnItem.variant).selectinload(ProductVariant.product),
    )


def get_sale_return(db: Session, return_id: int) -> SaleReturn:
    ret = db.scalar(_return_query().where(SaleReturn.id == return_id))
    if ret is None:
        raise NotFoundError("Sale return not found.")
    return ret


def list_sale_returns(
    db: Session,
    sale_id: int | None,
    customer_id: int | None,
    search: str | None,
    limit: int,
    offset: int,
) -> tuple[list[SaleReturn], int]:
    statement = _return_query().order_by(SaleReturn.return_date.desc(), SaleReturn.id.desc())
    count_statement = select(func.count(SaleReturn.id))
    filters = []
    if sale_id is not None:
        filters.append(SaleReturn.sale_id == sale_id)
    if customer_id is not None:
        filters.append(SaleReturn.customer_id == customer_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                SaleReturn.return_number.ilike(pattern),
                SaleReturn.reason.ilike(pattern),
            )
        )
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = int(db.scalar(count_statement) or 0)
    items = list(db.scalars(statement.offset(offset).limit(limit)).unique().all())
    return items, total
