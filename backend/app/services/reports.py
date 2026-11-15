from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.models.catalog import (
    Category,
    Department,
    DepartmentCode,
    Product,
    ProductVariant,
)
from app.models.customer import Customer
from app.models.inventory import StockMovement, StockMovementType
from app.models.invoice import Invoice, InvoiceStatus
from app.models.payment import Payment
from app.models.purchase import Purchase, PurchaseStatus
from app.models.sale import Sale, SaleStatus
from app.models.supplier import Supplier
from app.schemas.financial import GrossProfitGroupBy
from app.schemas.reports import (
    DepartmentInventorySummary,
    ReportName,
    ReportPage,
    ReportPreset,
    ReportRange,
    ReportsOverview,
    ReportSummary,
    ReportTrend,
)
from app.services.financial import gross_profit_report

MONEY_QUANTUM = Decimal("0.01")
INBOUND = tuple(item.value for item in StockMovementType if item.is_inbound)


def _money(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _money_text(value: Decimal | None) -> str:
    return f"{_money(value):.2f}"


def resolve_range(preset: ReportPreset, start_date: date | None, end_date: date | None) -> ReportRange:
    today = datetime.now(UTC).date()
    if preset == ReportPreset.TODAY:
        start_date = end_date = today
    elif preset == ReportPreset.THIS_WEEK:
        start_date = today - timedelta(days=today.weekday())
        end_date = today
    elif preset == ReportPreset.THIS_MONTH:
        start_date = today.replace(day=1)
        end_date = today
    elif start_date is None or end_date is None:
        raise BusinessRuleError("Custom reports require both start_date and end_date.")
    if start_date > end_date:
        raise BusinessRuleError("start_date must be on or before end_date.")
    return ReportRange(preset=preset, start_date=start_date, end_date=end_date)


def _range_filters(column, date_range: ReportRange):
    return [
        column >= datetime.combine(date_range.start_date, time.min),
        column < datetime.combine(date_range.end_date + timedelta(days=1), time.min),
    ]


def _inventory_subquery():
    return (
        select(
            StockMovement.variant_id.label("variant_id"),
            func.coalesce(
                func.sum(
                    case(
                        (StockMovement.movement_type.in_(INBOUND), StockMovement.quantity),
                        else_=-StockMovement.quantity,
                    )
                ),
                0,
            ).label("current_stock"),
        )
        .group_by(StockMovement.variant_id)
        .subquery()
    )


def _inventory_statement(department_code: DepartmentCode | None = None):
    stock = _inventory_subquery()
    statement = (
        select(
            ProductVariant,
            Product.name.label("product_name"),
            Category.name.label("category_name"),
            Department.code.label("department_code"),
            Department.name.label("department_name"),
            func.coalesce(stock.c.current_stock, 0).label("current_stock"),
        )
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Category, Category.id == Product.category_id)
        .join(Department, Department.id == Category.department_id)
        .outerjoin(stock, stock.c.variant_id == ProductVariant.id)
    )
    if department_code:
        statement = statement.where(Department.code == department_code.value)
    return statement


def _inventory_item(row) -> dict[str, Any]:
    stock = int(row.current_stock or 0)
    threshold = int(row.ProductVariant.low_stock_threshold or 0)
    return {
        "variant_id": row.ProductVariant.id,
        "product_name": row.product_name,
        "department_code": str(row.department_code),
        "department_name": row.department_name,
        "category_name": row.category_name,
        "sku": row.ProductVariant.sku,
        "size": row.ProductVariant.size,
        "color": row.ProductVariant.color,
        "current_stock": stock,
        "average_cost": _money_text(row.ProductVariant.average_cost),
        "inventory_value": _money_text(Decimal(stock) * row.ProductVariant.average_cost),
        "low_stock_threshold": threshold,
        "is_low_stock": stock <= threshold and stock > 0,
        "is_out_of_stock": stock <= 0,
        "is_active": row.ProductVariant.is_active,
    }


def _date_group(column):
    return func.date(column).label("period")


def reports_overview(db: Session, date_range: ReportRange) -> ReportsOverview:
    sales_filter = [Sale.status == SaleStatus.POSTED, *_range_filters(Sale.sale_date, date_range)]
    purchase_filter = [Purchase.status == PurchaseStatus.POSTED, *_range_filters(Purchase.purchase_date, date_range)]
    payment_filter = _range_filters(Payment.payment_date, date_range)
    invoice_filter = [Invoice.status == InvoiceStatus.ISSUED, *_range_filters(Invoice.invoice_date, date_range)]

    sales_count, sales_revenue = db.execute(
        select(func.count(Sale.id), func.coalesce(func.sum(Sale.total_amount), 0)).where(*sales_filter)
    ).one()
    purchases_count, purchases_total = db.execute(
        select(func.count(Purchase.id), func.coalesce(func.sum(Purchase.total_amount), 0)).where(*purchase_filter)
    ).one()
    payments_count, payments_total = db.execute(
        select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0)).where(*payment_filter)
    ).one()
    invoice_count = int(db.scalar(select(func.count(Invoice.id)).where(*invoice_filter)) or 0)
    outstanding_invoices = int(
        db.scalar(select(func.count(Invoice.id)).where(*invoice_filter, Invoice.amount_paid < Invoice.total_amount))
        or 0
    )

    cogs_report = gross_profit_report(db, date_range.start_date, date_range.end_date, GrossProfitGroupBy.DAY)
    stock = _inventory_subquery()
    inventory_rows = db.execute(
        select(ProductVariant, func.coalesce(stock.c.current_stock, 0).label("current_stock")).outerjoin(
            stock, stock.c.variant_id == ProductVariant.id
        )
    ).all()
    inventory_variants = len(inventory_rows)
    inventory_units = sum(max(int(row.current_stock or 0), 0) for row in inventory_rows)
    low_stock = sum(
        1
        for row in inventory_rows
        if 0 < int(row.current_stock or 0) <= int(row.ProductVariant.low_stock_threshold or 0)
    )
    out_stock = sum(1 for row in inventory_rows if int(row.current_stock or 0) <= 0)
    customers_count = int(
        db.scalar(
            select(func.count(Customer.id)).where(
                Customer.is_active.is_(True), *_range_filters(Customer.created_at, date_range)
            )
        )
        or 0
    )
    suppliers_count = int(
        db.scalar(
            select(func.count(Supplier.id)).where(
                Supplier.is_active.is_(True), *_range_filters(Supplier.created_at, date_range)
            )
        )
        or 0
    )

    trend_map: dict[str, dict[str, Decimal]] = {}
    for period in cogs_report.periods:
        trend_map[period.period] = {
            "sales_revenue": Decimal(period.sales_revenue),
            "cogs": Decimal(period.cogs),
            "gross_profit": Decimal(period.gross_profit),
            "purchases_total": Decimal("0.00"),
            "payments_total": Decimal("0.00"),
        }
    for period, total in db.execute(
        select(_date_group(Purchase.purchase_date), func.coalesce(func.sum(Purchase.total_amount), 0))
        .where(*purchase_filter)
        .group_by(_date_group(Purchase.purchase_date))
        .order_by(_date_group(Purchase.purchase_date))
    ).all():
        trend_map.setdefault(
            str(period),
            {
                "sales_revenue": Decimal("0.00"),
                "cogs": Decimal("0.00"),
                "gross_profit": Decimal("0.00"),
                "purchases_total": Decimal("0.00"),
                "payments_total": Decimal("0.00"),
            },
        )["purchases_total"] = _money(total)
    for period, total in db.execute(
        select(_date_group(Payment.payment_date), func.coalesce(func.sum(Payment.amount), 0))
        .where(*payment_filter)
        .group_by(_date_group(Payment.payment_date))
        .order_by(_date_group(Payment.payment_date))
    ).all():
        trend_map.setdefault(
            str(period),
            {
                "sales_revenue": Decimal("0.00"),
                "cogs": Decimal("0.00"),
                "gross_profit": Decimal("0.00"),
                "purchases_total": Decimal("0.00"),
                "payments_total": Decimal("0.00"),
            },
        )["payments_total"] = _money(total)
    trends = [
        ReportTrend(period=period, **{key: _money_text(values[key]) for key in values})
        for period, values in sorted(trend_map.items())
    ]

    department_rows = db.execute(
        select(
            Department.code,
            Department.name,
            func.count(ProductVariant.id),
            func.coalesce(func.sum(case((stock.c.current_stock > 0, stock.c.current_stock), else_=0)), 0),
        )
        .join(Category, Category.department_id == Department.id)
        .join(Product, Product.category_id == Category.id)
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .outerjoin(stock, stock.c.variant_id == ProductVariant.id)
        .group_by(Department.id, Department.code, Department.name)
        .order_by(Department.code)
    ).all()
    department_summaries = []
    for code, name, variants, units in department_rows:
        dept_stock = db.execute(_inventory_statement(DepartmentCode(code))).all()
        department_summaries.append(
            DepartmentInventorySummary(
                department=str(name),
                variants=int(variants),
                units=int(units or 0),
                low_stock_variants=sum(
                    1
                    for row in dept_stock
                    if 0 < int(row.current_stock or 0) <= int(row.ProductVariant.low_stock_threshold or 0)
                ),
                out_of_stock_variants=sum(1 for row in dept_stock if int(row.current_stock or 0) <= 0),
            )
        )

    summary = ReportSummary(
        sales_count=int(sales_count or 0),
        sales_revenue=_money_text(sales_revenue),
        purchases_count=int(purchases_count or 0),
        purchases_total=_money_text(purchases_total),
        payments_count=int(payments_count or 0),
        payments_total=_money_text(payments_total),
        invoice_count=invoice_count,
        outstanding_invoices=outstanding_invoices,
        customers_count=customers_count,
        suppliers_count=suppliers_count,
        inventory_variants=inventory_variants,
        inventory_units=inventory_units,
        low_stock_variants=low_stock,
        out_of_stock_variants=out_stock,
        cogs=f"{cogs_report.cogs:.2f}",
        gross_profit=f"{cogs_report.gross_profit:.2f}",
        gross_margin_percent=f"{cogs_report.gross_margin_percent:.2f}",
    )
    return ReportsOverview(
        date_range=date_range, summary=summary, trends=trends, inventory_by_department=department_summaries
    )


def _page(
    report: ReportName,
    date_range: ReportRange,
    statement,
    count_statement,
    db: Session,
    limit: int,
    offset: int,
    mapper,
) -> ReportPage:
    total = int(db.scalar(count_statement) or 0)
    rows = db.execute(statement.offset(offset).limit(limit)).all()
    return ReportPage(
        report=report,
        date_range=date_range,
        items=[mapper(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def report_page(db: Session, report: ReportName, date_range: ReportRange, limit: int, offset: int) -> ReportPage:
    if report == ReportName.SALES:
        filters = [Sale.status == SaleStatus.POSTED, *_range_filters(Sale.sale_date, date_range)]
        statement = (
            select(Sale, Customer.name.label("customer_name"))
            .join(Customer, Customer.id == Sale.customer_id)
            .where(*filters)
            .order_by(Sale.sale_date.desc(), Sale.id.desc())
        )
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Sale.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Sale.id,
                "sale_number": row.Sale.sale_number,
                "sale_date": row.Sale.sale_date,
                "customer_name": row.customer_name,
                "total_amount": _money_text(row.Sale.total_amount),
                "status": row.Sale.status.value,
            },
        )
    if report == ReportName.PURCHASES:
        filters = [Purchase.status == PurchaseStatus.POSTED, *_range_filters(Purchase.purchase_date, date_range)]
        statement = (
            select(Purchase, Supplier.name.label("supplier_name"))
            .join(Supplier, Supplier.id == Purchase.supplier_id)
            .where(*filters)
            .order_by(Purchase.purchase_date.desc(), Purchase.id.desc())
        )
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Purchase.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Purchase.id,
                "purchase_number": row.Purchase.purchase_number,
                "purchase_date": row.Purchase.purchase_date,
                "supplier_name": row.supplier_name,
                "total_amount": _money_text(row.Purchase.total_amount),
                "status": row.Purchase.status.value,
            },
        )
    if report in (ReportName.INVENTORY, ReportName.WOMEN_INVENTORY, ReportName.MEN_INVENTORY):
        department = {
            ReportName.WOMEN_INVENTORY: DepartmentCode.WOMEN,
            ReportName.MEN_INVENTORY: DepartmentCode.MEN,
        }.get(report)
        statement = _inventory_statement(department).order_by(ProductVariant.sku)
        count_statement = (
            select(func.count(ProductVariant.id))
            .join(Product, Product.id == ProductVariant.product_id)
            .join(Category, Category.id == Product.category_id)
            .join(Department, Department.id == Category.department_id)
        )
        if department:
            count_statement = count_statement.where(Department.code == department.value)
        return _page(report, date_range, statement, count_statement, db, limit, offset, _inventory_item)
    if report == ReportName.STOCK_MOVEMENTS:
        filters = _range_filters(StockMovement.created_at, date_range)
        statement = (
            select(
                StockMovement,
                ProductVariant.sku,
                Product.name.label("product_name"),
                Department.name.label("department_name"),
            )
            .join(ProductVariant, ProductVariant.id == StockMovement.variant_id)
            .join(Product, Product.id == ProductVariant.product_id)
            .join(Category, Category.id == Product.category_id)
            .join(Department, Department.id == Category.department_id)
            .where(*filters)
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        )
        return _page(
            report,
            date_range,
            statement,
            select(func.count(StockMovement.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.StockMovement.id,
                "created_at": row.StockMovement.created_at,
                "movement_type": row.StockMovement.movement_type.value,
                "quantity": row.StockMovement.quantity,
                "unit_cost": _money_text(row.StockMovement.unit_cost)
                if row.StockMovement.unit_cost is not None
                else None,
                "sku": row.sku,
                "product_name": row.product_name,
                "department_name": row.department_name,
                "reference_type": row.StockMovement.reference_type,
                "reference_id": row.StockMovement.reference_id,
            },
        )
    if report == ReportName.CUSTOMERS:
        filters = _range_filters(Customer.created_at, date_range)
        statement = select(Customer).where(*filters).order_by(Customer.created_at.desc(), Customer.id.desc())
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Customer.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Customer.id,
                "name": row.Customer.name,
                "phone": row.Customer.phone,
                "email": row.Customer.email,
                "is_walk_in": row.Customer.is_walk_in,
                "is_active": row.Customer.is_active,
                "created_at": row.Customer.created_at,
            },
        )
    if report == ReportName.SUPPLIERS:
        filters = _range_filters(Supplier.created_at, date_range)
        statement = select(Supplier).where(*filters).order_by(Supplier.created_at.desc(), Supplier.id.desc())
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Supplier.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Supplier.id,
                "name": row.Supplier.name,
                "contact_person": row.Supplier.contact_person,
                "phone": row.Supplier.phone,
                "email": row.Supplier.email,
                "is_active": row.Supplier.is_active,
                "created_at": row.Supplier.created_at,
            },
        )
    if report == ReportName.INVOICES:
        filters = _range_filters(Invoice.invoice_date, date_range)
        statement = (
            select(Invoice, Customer.name.label("customer_name"))
            .join(Customer, Customer.id == Invoice.customer_id)
            .where(*filters)
            .order_by(Invoice.invoice_date.desc(), Invoice.id.desc())
        )
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Invoice.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Invoice.id,
                "invoice_number": row.Invoice.invoice_number,
                "invoice_date": row.Invoice.invoice_date,
                "customer_name": row.customer_name,
                "total_amount": _money_text(row.Invoice.total_amount),
                "amount_paid": _money_text(row.Invoice.amount_paid),
                "remaining_amount": _money_text(row.Invoice.total_amount - row.Invoice.amount_paid),
                "payment_status": row.Invoice.payment_status.value,
                "status": row.Invoice.status.value,
            },
        )
    if report == ReportName.PAYMENTS:
        filters = _range_filters(Payment.payment_date, date_range)
        statement = (
            select(Payment, Invoice.invoice_number)
            .join(Invoice, Invoice.id == Payment.invoice_id)
            .where(*filters)
            .order_by(Payment.payment_date.desc(), Payment.id.desc())
        )
        return _page(
            report,
            date_range,
            statement,
            select(func.count(Payment.id)).where(*filters),
            db,
            limit,
            offset,
            lambda row: {
                "id": row.Payment.id,
                "payment_date": row.Payment.payment_date,
                "invoice_number": row.invoice_number,
                "amount": _money_text(row.Payment.amount),
                "payment_method": row.Payment.payment_method.value,
                "is_reversal": row.Payment.is_reversal,
                "reference": row.Payment.reference,
            },
        )
    raise BusinessRuleError(f"Unsupported report: {report.value}")
