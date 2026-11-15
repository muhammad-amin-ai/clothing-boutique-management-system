from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.catalog import Category, Department, Product, ProductVariant
from app.models.inventory import StockMovement, StockMovementType
from app.schemas.inventory import StockMovementCreate
from app.services import audit as audit_service

MONEY_QUANTUM = Decimal("0.01")
INBOUND_TYPES = (
    StockMovementType.OPENING_STOCK,
    StockMovementType.PURCHASE,
    StockMovementType.SALE_RETURN,
    StockMovementType.ADJUSTMENT_IN,
)


def _stock_expression():
    return func.coalesce(
        func.sum(
            case(
                (StockMovement.movement_type.in_(INBOUND_TYPES), StockMovement.quantity),
                else_=-StockMovement.quantity,
            )
        ),
        0,
    )


def _stock_subquery():
    return (
        select(StockMovement.variant_id.label("variant_id"), _stock_expression().label("current_stock"))
        .group_by(StockMovement.variant_id)
        .subquery()
    )


def current_stock(db: Session, variant_id: int) -> int:
    value = db.scalar(select(func.coalesce(_stock_expression(), 0)).where(StockMovement.variant_id == variant_id))
    return int(value or 0)


def _variant_for_update(db: Session, variant_id: int) -> ProductVariant:
    variant = db.scalar(select(ProductVariant).where(ProductVariant.id == variant_id).with_for_update())
    if variant is None:
        raise NotFoundError("Product variant not found.")
    if not variant.is_active:
        raise BusinessRuleError("Inactive product variants cannot receive stock movements.")
    return variant


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def post_movement(db: Session, variant_id: int, request: StockMovementCreate, created_by_id: int) -> StockMovement:
    variant = _variant_for_update(db, variant_id)
    stock_before = current_stock(db, variant_id)
    if not request.movement_type.is_inbound and stock_before < request.quantity:
        raise BusinessRuleError(f"Insufficient stock. Available quantity is {stock_before}.")
    if request.movement_type.is_inbound:
        if request.unit_cost is None:
            raise BusinessRuleError("Unit cost is required for inbound stock movements.")
        existing_value = Decimal(stock_before) * (variant.average_cost or Decimal("0.00"))
        received_value = Decimal(request.quantity) * request.unit_cost
        total_quantity = stock_before + request.quantity
        variant.average_cost = _quantize(
            (existing_value + received_value) / Decimal(total_quantity) if total_quantity else request.unit_cost
        )
    movement = StockMovement(
        variant_id=variant_id,
        movement_type=request.movement_type,
        quantity=request.quantity,
        unit_cost=request.unit_cost,
        reference_type=request.reference_type,
        reference_id=request.reference_id,
        notes=request.notes,
        created_by_id=created_by_id,
        created_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(movement)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="stock.adjusted",
        entity_type="stock_movement",
        entity_id=movement.id,
        details={
            "variant_id": variant_id,
            "movement_type": request.movement_type.value,
            "quantity": request.quantity,
            "unit_cost": request.unit_cost,
            "reference_type": request.reference_type,
            "reference_id": request.reference_id,
        },
    )
    db.commit()
    db.refresh(movement)
    return movement


def _base_inventory_query():
    stock_subquery = _stock_subquery()
    statement = (
        select(
            ProductVariant,
            Product,
            Category,
            Department,
            func.coalesce(stock_subquery.c.current_stock, 0).label("current_stock"),
        )
        .join(ProductVariant.product)
        .join(Product.category)
        .join(Category.department)
        .outerjoin(stock_subquery, stock_subquery.c.variant_id == ProductVariant.id)
    )
    return statement, stock_subquery


def _filters(
    search: str | None,
    department: str | None,
    category_id: int | None,
    is_active: bool | None,
    low_stock: bool,
    out_of_stock: bool,
    stock_column: Any,
):
    conditions = []
    if search:
        term = f"%{search.strip()}%"
        conditions.append(
            or_(Product.name.ilike(term), ProductVariant.sku.ilike(term), ProductVariant.barcode.ilike(term))
        )
    if department:
        conditions.append(Department.code == department.strip().lower())
    if category_id is not None:
        conditions.append(Category.id == category_id)
    if is_active is not None:
        conditions.append(ProductVariant.is_active.is_(is_active))
    if low_stock:
        conditions.extend((stock_column > 0, stock_column <= ProductVariant.low_stock_threshold))
    if out_of_stock:
        conditions.append(stock_column <= 0)
    return conditions


def _row_to_item(row) -> dict[str, Any]:
    variant, product, category, department, stock = row
    stock = int(stock or 0)
    return {
        "variant_id": variant.id,
        "product_id": product.id,
        "product_name": product.name,
        "department_code": str(department.code),
        "department_name": department.name,
        "category_name": category.name,
        "size": variant.size,
        "color": variant.color,
        "sku": variant.sku,
        "barcode": variant.barcode,
        "purchase_price": variant.purchase_price,
        "selling_price": variant.selling_price,
        "average_cost": variant.average_cost,
        "current_stock": stock,
        "low_stock_threshold": variant.low_stock_threshold,
        "is_low_stock": stock > 0 and stock <= variant.low_stock_threshold,
        "is_out_of_stock": stock <= 0,
        "is_active": variant.is_active,
    }


def list_inventory(
    db: Session,
    search: str | None,
    department: str | None,
    category_id: int | None,
    is_active: bool | None,
    low_stock: bool,
    out_of_stock: bool,
    limit: int,
    offset: int,
):
    statement, stock_subquery = _base_inventory_query()
    stock_column = func.coalesce(stock_subquery.c.current_stock, 0)
    conditions = _filters(search, department, category_id, is_active, low_stock, out_of_stock, stock_column)
    if conditions:
        statement = statement.where(*conditions)
    count_statement = (
        select(func.count(ProductVariant.id))
        .select_from(ProductVariant)
        .join(ProductVariant.product)
        .join(Product.category)
        .join(Category.department)
        .outerjoin(stock_subquery, stock_subquery.c.variant_id == ProductVariant.id)
    )
    if conditions:
        count_statement = count_statement.where(*conditions)
    total = int(db.scalar(count_statement) or 0)
    rows = db.execute(
        statement.order_by(Product.name, ProductVariant.color, ProductVariant.size, ProductVariant.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return [_row_to_item(row) for row in rows], total


def get_inventory_item(db: Session, variant_id: int):
    statement, _ = _base_inventory_query()
    row = db.execute(statement.where(ProductVariant.id == variant_id)).first()
    if row is None:
        raise NotFoundError("Product variant not found.")
    return _row_to_item(row)


def list_movements(db: Session, variant_id: int) -> list[StockMovement]:
    if db.get(ProductVariant, variant_id) is None:
        raise NotFoundError("Product variant not found.")
    return list(
        db.scalars(
            select(StockMovement)
            .where(StockMovement.variant_id == variant_id)
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        ).all()
    )


def get_detail(db: Session, variant_id: int):
    item = get_inventory_item(db, variant_id)
    item["movements"] = list_movements(db, variant_id)
    return item


def dashboard(db: Session) -> dict[str, int]:
    statement, _stock_subquery = _base_inventory_query()
    rows = db.execute(statement.where(ProductVariant.is_active.is_(True))).all()
    items = [_row_to_item(row) for row in rows]
    return {
        "total_variants": len(items),
        "total_units": sum(item["current_stock"] for item in items),
        "low_stock_variants": sum(item["is_low_stock"] for item in items),
        "out_of_stock_variants": sum(item["is_out_of_stock"] for item in items),
        "women_units": sum(item["current_stock"] for item in items if item["department_code"] == "women"),
        "men_units": sum(item["current_stock"] for item in items if item["department_code"] == "men"),
    }
