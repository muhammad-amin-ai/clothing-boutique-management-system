from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.expense import Expense, ExpenseCategory
from app.schemas.expense import (
    ExpenseCategoryBreakdown,
    ExpenseCreate,
    ExpenseUpdate,
    NetProfitReport,
)
from app.schemas.financial import GrossProfitGroupBy
from app.services import audit as audit_service
from app.services.financial import gross_profit_report

MONEY_QUANTUM = Decimal("0.01")
PERCENT_QUANTUM = Decimal("0.01")


def _money(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _percent(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(PERCENT_QUANTUM, rounding=ROUND_HALF_UP)


def create_expense(db: Session, request: ExpenseCreate, user_id: int) -> Expense:
    expense = Expense(
        expense_date=request.expense_date,
        category=request.category,
        title=request.title.strip(),
        amount=_money(request.amount),
        payment_method=request.payment_method,
        reference=request.reference.strip() if request.reference else None,
        notes=request.notes.strip() if request.notes else None,
        created_by_id=user_id,
        created_at=datetime.now(UTC).replace(tzinfo=None),
        updated_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(expense)
    db.flush()

    audit_service.record(
        db,
        actor_user_id=user_id,
        action="expense.create",
        entity_type="expense",
        entity_id=expense.id,
        details={
            "title": expense.title,
            "category": expense.category.value,
            "amount": expense.amount,
            "payment_method": expense.payment_method.value,
        },
    )
    db.commit()
    db.refresh(expense)
    return expense


def get_expense(db: Session, expense_id: int) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise NotFoundError("Expense not found.")
    return expense


def list_expenses(
    db: Session,
    category: ExpenseCategory | None,
    start_date: date | None,
    end_date: date | None,
    search: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Expense], int, Decimal]:
    statement = select(Expense).order_by(Expense.expense_date.desc(), Expense.id.desc())
    count_statement = select(func.count(Expense.id))
    sum_statement = select(func.coalesce(func.sum(Expense.amount), 0))

    filters = []
    if category is not None:
        filters.append(Expense.category == category)
    if start_date is not None:
        filters.append(Expense.expense_date >= start_date)
    if end_date is not None:
        filters.append(Expense.expense_date <= end_date)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(or_(Expense.title.ilike(pattern), Expense.reference.ilike(pattern)))

    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
        sum_statement = sum_statement.where(*filters)

    total = int(db.scalar(count_statement) or 0)
    total_amount = _money(Decimal(db.scalar(sum_statement) or 0))
    items = list(db.scalars(statement.offset(offset).limit(limit)).all())
    return items, total, total_amount


def update_expense(db: Session, expense_id: int, request: ExpenseUpdate, user_id: int) -> Expense:
    expense = get_expense(db, expense_id)
    if request.expense_date is not None:
        expense.expense_date = request.expense_date
    if request.category is not None:
        expense.category = request.category
    if request.title is not None:
        expense.title = request.title.strip()
    if request.amount is not None:
        expense.amount = _money(request.amount)
    if request.payment_method is not None:
        expense.payment_method = request.payment_method
    if request.reference is not None:
        expense.reference = request.reference.strip() if request.reference else None
    if request.notes is not None:
        expense.notes = request.notes.strip() if request.notes else None
    expense.updated_at = datetime.now(UTC).replace(tzinfo=None)

    audit_service.record(
        db,
        actor_user_id=user_id,
        action="expense.update",
        entity_type="expense",
        entity_id=expense.id,
        details={"title": expense.title, "amount": expense.amount},
    )
    db.commit()
    db.refresh(expense)
    return expense


def delete_expense(db: Session, expense_id: int, user_id: int) -> None:
    expense = get_expense(db, expense_id)
    details = {"title": expense.title, "amount": expense.amount, "category": expense.category.value}
    db.delete(expense)
    audit_service.record(
        db,
        actor_user_id=user_id,
        action="expense.delete",
        entity_type="expense",
        entity_id=expense_id,
        details=details,
    )
    db.commit()


def get_net_profit_report(db: Session, start_date: date | None, end_date: date | None) -> NetProfitReport:
    gp_report = gross_profit_report(db, start_date, end_date, GrossProfitGroupBy.DAY)

    filters = []
    if start_date is not None:
        filters.append(Expense.expense_date >= start_date)
    if end_date is not None:
        filters.append(Expense.expense_date <= end_date)

    expense_sum_query = select(func.coalesce(func.sum(Expense.amount), 0))
    if filters:
        expense_sum_query = expense_sum_query.where(*filters)
    total_expenses = _money(Decimal(db.scalar(expense_sum_query) or 0))

    breakdown_query = select(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0),
        func.count(Expense.id),
    ).group_by(Expense.category)
    if filters:
        breakdown_query = breakdown_query.where(*filters)

    breakdown_rows = db.execute(breakdown_query).all()
    expense_breakdown = [
        ExpenseCategoryBreakdown(
            category=row[0],
            total_amount=_money(Decimal(row[1] or 0)),
            count=int(row[2] or 0),
        )
        for row in breakdown_rows
    ]

    net_profit = _money(gp_report.gross_profit - total_expenses)
    net_margin_percent = _percent(
        (net_profit / gp_report.sales_revenue * Decimal(100)) if gp_report.sales_revenue > Decimal(0) else Decimal(0)
    )

    return NetProfitReport(
        start_date=start_date,
        end_date=end_date,
        sales_revenue=gp_report.sales_revenue,
        cogs=gp_report.cogs,
        gross_profit=gp_report.gross_profit,
        gross_margin_percent=gp_report.gross_margin_percent,
        total_expenses=total_expenses,
        net_profit=net_profit,
        net_margin_percent=net_margin_percent,
        expense_breakdown=expense_breakdown,
    )
