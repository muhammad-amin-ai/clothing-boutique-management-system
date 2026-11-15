from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.models.sale import Sale, SaleItem, SaleStatus
from app.schemas.financial import (
    GrossProfitGroupBy,
    GrossProfitPeriod,
    GrossProfitReport,
)

MONEY_QUANTUM = Decimal("0.01")
PERCENT_QUANTUM = Decimal("0.01")


def _money(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _percent(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(PERCENT_QUANTUM, rounding=ROUND_HALF_UP)


def _margin(revenue: Decimal, gross_profit: Decimal) -> Decimal:
    return _percent((gross_profit / revenue) * Decimal(100) if revenue else Decimal(0))


def _period_key(day_value: date | datetime | str, group_by: GrossProfitGroupBy) -> str:
    day_key = str(day_value)[:10]
    return day_key if group_by == GrossProfitGroupBy.DAY else day_key[:7]


def _date_filters(start_date: date | None, end_date: date | None):
    filters = [Sale.status == SaleStatus.POSTED]
    if start_date:
        filters.append(Sale.sale_date >= datetime.combine(start_date, time.min))
    if end_date:
        filters.append(Sale.sale_date < datetime.combine(end_date + timedelta(days=1), time.min))
    return filters


def gross_profit_report(
    db: Session,
    start_date: date | None,
    end_date: date | None,
    group_by: GrossProfitGroupBy,
) -> GrossProfitReport:
    if start_date and end_date and start_date > end_date:
        raise BusinessRuleError("start_date must be on or before end_date.")

    sale_day = func.date(Sale.sale_date).label("sale_day")
    filters = _date_filters(start_date, end_date)

    # Aggregate revenue at sale level so multi-line sales do not multiply revenue
    # when COGS is joined through SaleItem.
    revenue_rows = db.execute(
        select(
            sale_day,
            func.count(Sale.id).label("sales_count"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("sales_revenue"),
        )
        .where(*filters)
        .group_by(sale_day)
        .order_by(sale_day)
    ).all()

    # COGS is derived only from immutable SaleItem WAC snapshots. This query is
    # separate from revenue aggregation to avoid multiplying Sale.total_amount
    # for sales containing more than one item.
    cogs_rows = db.execute(
        select(
            sale_day,
            func.coalesce(func.sum(SaleItem.quantity), 0).label("units_sold"),
            func.coalesce(func.sum(SaleItem.quantity * SaleItem.cost_snapshot), 0).label("cogs"),
        )
        .join(Sale, Sale.id == SaleItem.sale_id)
        .where(*filters)
        .group_by(sale_day)
        .order_by(sale_day)
    ).all()

    grouped: dict[str, dict[str, Decimal | int]] = {}
    for row in revenue_rows:
        key = _period_key(row.sale_day, group_by)
        bucket = grouped.setdefault(
            key, {"sales_count": 0, "units_sold": 0, "sales_revenue": Decimal("0.00"), "cogs": Decimal("0.00")}
        )
        bucket["sales_count"] += int(row.sales_count or 0)
        bucket["sales_revenue"] += _money(row.sales_revenue)

    for row in cogs_rows:
        key = _period_key(row.sale_day, group_by)
        bucket = grouped.setdefault(
            key, {"sales_count": 0, "units_sold": 0, "sales_revenue": Decimal("0.00"), "cogs": Decimal("0.00")}
        )
        bucket["units_sold"] += int(row.units_sold or 0)
        bucket["cogs"] += _money(row.cogs)

    periods = []
    total_sales = 0
    total_units = 0
    total_revenue = Decimal("0.00")
    total_cogs = Decimal("0.00")
    for key in sorted(grouped):
        bucket = grouped[key]
        revenue = _money(bucket["sales_revenue"])
        cogs = _money(bucket["cogs"])
        gross_profit = _money(revenue - cogs)
        sales_count = int(bucket["sales_count"])
        units_sold = int(bucket["units_sold"])
        periods.append(
            GrossProfitPeriod(
                period=key,
                sales_count=sales_count,
                units_sold=units_sold,
                sales_revenue=revenue,
                cogs=cogs,
                gross_profit=gross_profit,
                gross_margin_percent=_margin(revenue, gross_profit),
            )
        )
        total_sales += sales_count
        total_units += units_sold
        total_revenue += revenue
        total_cogs += cogs

    total_revenue = _money(total_revenue)
    total_cogs = _money(total_cogs)
    total_profit = _money(total_revenue - total_cogs)
    return GrossProfitReport(
        start_date=start_date,
        end_date=end_date,
        group_by=group_by,
        sales_count=total_sales,
        units_sold=total_units,
        sales_revenue=total_revenue,
        cogs=total_cogs,
        gross_profit=total_profit,
        gross_margin_percent=_margin(total_revenue, total_profit),
        periods=periods,
    )
