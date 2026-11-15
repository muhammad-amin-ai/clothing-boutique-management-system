from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.payment import PaymentMethod


class SaleReturnItemCreate(BaseModel):
    sale_item_id: int
    variant_id: int
    quantity: int = Field(gt=0)
    refund_amount: Decimal = Field(ge=Decimal("0.00"), decimal_places=2)
    restock: bool = True


class SaleReturnCreate(BaseModel):
    sale_id: int
    reason: str = Field(min_length=1, max_length=255)
    refund_method: PaymentMethod = PaymentMethod.CASH
    notes: str | None = None
    items: list[SaleReturnItemCreate] = Field(min_length=1)


class SaleReturnItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sale_return_id: int
    sale_item_id: int
    variant_id: int
    quantity: int
    unit_price: Decimal
    refund_amount: Decimal
    restock: bool
    variant_sku: str | None = None
    product_name: str | None = None
    size: str | None = None
    color: str | None = None


class SaleReturnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    return_number: str
    sale_id: int
    customer_id: int
    customer_name: str | None = None
    sale_number: str | None = None
    return_date: datetime
    reason: str
    total_refund_amount: Decimal
    refund_method: PaymentMethod
    notes: str | None
    created_by_id: int | None
    created_at: datetime
    items: list[SaleReturnItemRead]


class SaleReturnListResponse(BaseModel):
    items: list[SaleReturnRead]
    total: int
