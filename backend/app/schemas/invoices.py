from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.payments import PaymentRead

InvoiceNumber = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)]
InvoiceNotes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class InvoiceCreate(BaseModel):
    sale_id: int = Field(gt=0)
    invoice_number: InvoiceNumber
    invoice_date: date
    notes: InvoiceNotes | None = None


class InvoiceItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sale_item_id: int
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


class InvoiceRead(BaseModel):
    id: int
    sale_id: int
    sale_number: str
    customer_id: int
    customer_name: str
    customer_is_walk_in: bool
    invoice_number: str
    invoice_date: datetime
    status: str
    payment_status: str
    subtotal: Decimal
    discount_total: Decimal
    total_amount: Decimal
    amount_paid: Decimal
    remaining_amount: Decimal
    notes: str | None
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime
    items: list[InvoiceItemRead]
    payments: list[PaymentRead]


class InvoiceListResponse(BaseModel):
    items: list[InvoiceRead]
    total: int
    limit: int
    offset: int


class InvoiceBusinessProfileRead(BaseModel):
    business_name: str
    business_type: str
    phone: str | None
    email: str | None
    address: str | None
    currency: str
