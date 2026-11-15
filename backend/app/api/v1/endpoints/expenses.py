from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.expense import ExpenseCategory
from app.models.user import UserRole
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseListResponse,
    ExpenseRead,
    ExpenseUpdate,
    NetProfitReport,
)
from app.services import expense as expense_service

router = APIRouter(prefix="/expenses", tags=["expenses"])

WriteRoles = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)
FinancialViewRoles = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def create_expense(
    request: ExpenseCreate,
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(WriteRoles)],
) -> ExpenseRead:
    expense = expense_service.create_expense(db, request, current_user.id)
    return ExpenseRead.model_validate(expense)


@router.get("", response_model=ExpenseListResponse)
def list_expenses(
    db: DbSession,
    current_user: CurrentUser,
    category: ExpenseCategory | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ExpenseListResponse:
    items, total, total_amount = expense_service.list_expenses(
        db, category, start_date, end_date, search, limit, offset
    )
    return ExpenseListResponse(
        items=[ExpenseRead.model_validate(item) for item in items],
        total=total,
        total_amount=total_amount,
    )


@router.get("/net-profit-report", response_model=NetProfitReport)
def get_net_profit_report(
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(FinancialViewRoles)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> NetProfitReport:
    return expense_service.get_net_profit_report(db, start_date, end_date)


@router.get("/{expense_id}", response_model=ExpenseRead)
def get_expense(
    expense_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> ExpenseRead:
    expense = expense_service.get_expense(db, expense_id)
    return ExpenseRead.model_validate(expense)


@router.put("/{expense_id}", response_model=ExpenseRead)
def update_expense(
    expense_id: int,
    request: ExpenseUpdate,
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(WriteRoles)],
) -> ExpenseRead:
    expense = expense_service.update_expense(db, expense_id, request, current_user.id)
    return ExpenseRead.model_validate(expense)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(WriteRoles)],
) -> None:
    expense_service.delete_expense(db, expense_id, current_user.id)
