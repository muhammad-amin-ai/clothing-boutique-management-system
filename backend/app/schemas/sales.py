from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

SaleNumber = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)]
NotesText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Money = Annotated[Decimal, Field(max_digits=12, decimal_places=2, ge=0)]


class SaleItemCreate(BaseModel):
    variant_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100000)
    unit_price: Money | None = None
    discount_amount: Money = Decimal("0.00")


class SaleCreate(BaseModel):
    customer_id: int = Field(gt=0)
    sale_number: SaleNumber
    sale_date: date
    items: list[SaleItemCreate] = Field(min_length=1, max_length=200)
    notes: NotesText | None = None


class SaleItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    variant_id: int
    product_name: str
    sku: str
    size: str
    color: str
    quantity: int
    unit_price: Decimal
    discount_amount: Decimal
    line_subtotal: Decimal
    line_total: Decimal
    cost_snapshot: Decimal


class SaleRead(BaseModel):
    id: int
    customer_id: int
    customer_name: str
    customer_is_walk_in: bool
    sale_number: str
    sale_date: datetime
    status: str
    subtotal: Decimal
    discount_total: Decimal
    total_amount: Decimal
    notes: str | None
    created_by_id: int | None
    posted_by_id: int | None
    posted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    items: list[SaleItemRead]


class SaleListResponse(BaseModel):
    items: list[SaleRead]
    total: int
    limit: int
    offset: int
