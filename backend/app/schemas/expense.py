from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.expense import ExpenseCategory
from app.models.payment import PaymentMethod


class ExpenseCreate(BaseModel):
    expense_date: date
    category: ExpenseCategory
    title: str = Field(min_length=1, max_length=255)
    amount: Decimal = Field(gt=Decimal("0.00"), decimal_places=2)
    payment_method: PaymentMethod = PaymentMethod.CASH
    reference: str | None = Field(default=None, max_length=128)
    notes: str | None = None


class ExpenseUpdate(BaseModel):
    expense_date: date | None = None
    category: ExpenseCategory | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)
    amount: Decimal | None = Field(default=None, gt=Decimal("0.00"), decimal_places=2)
    payment_method: PaymentMethod | None = None
    reference: str | None = Field(default=None, max_length=128)
    notes: str | None = None


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    expense_date: date
    category: ExpenseCategory
    title: str
    amount: Decimal
    payment_method: PaymentMethod
    reference: str | None
    notes: str | None
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class ExpenseListResponse(BaseModel):
    items: list[ExpenseRead]
    total: int
    total_amount: Decimal


class ExpenseCategoryBreakdown(BaseModel):
    category: ExpenseCategory
    total_amount: Decimal
    count: int


class NetProfitReport(BaseModel):
    start_date: date | None
    end_date: date | None
    sales_revenue: Decimal
    cogs: Decimal
    gross_profit: Decimal
    gross_margin_percent: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    net_margin_percent: Decimal
    expense_breakdown: list[ExpenseCategoryBreakdown]
