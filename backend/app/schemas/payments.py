from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

PaymentReference = Annotated[str, StringConstraints(strip_whitespace=True, max_length=128)]
PaymentNotes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
PaymentIdempotencyKey = Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=128)]
PaymentMoney = Annotated[Decimal, Field(max_digits=12, decimal_places=2, gt=0)]


class PaymentMethodValue(StrEnum):
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"
    OTHER = "other"


class PaymentCreate(BaseModel):
    payment_date: date
    amount: PaymentMoney
    payment_method: PaymentMethodValue
    idempotency_key: PaymentIdempotencyKey
    reference: PaymentReference | None = None
    notes: PaymentNotes | None = None


class PaymentReversalCreate(BaseModel):
    reversal_date: date
    idempotency_key: PaymentIdempotencyKey
    reason: PaymentNotes


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    payment_date: datetime
    amount: Decimal
    payment_method: str
    idempotency_key: str
    reference: str | None
    notes: str | None
    is_reversal: bool
    reversal_of_id: int | None
    created_by_id: int | None
    created_at: datetime
