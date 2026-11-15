from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class SupplierCreate(BaseModel):
    name: Name
    contact_person: Name | None = None
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    address: OptionalText | None = None
    notes: OptionalText | None = None
    is_active: bool = True


class SupplierUpdate(SupplierCreate):
    pass


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    contact_person: str | None
    phone: str | None
    email: str | None
    address: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PurchaseItemCreate(BaseModel):
    variant_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=1_000_000_000)
    unit_cost: Money


class PurchaseCreate(BaseModel):
    supplier_id: int = Field(gt=0)
    purchase_number: str = Field(min_length=2, max_length=64)
    purchase_date: date
    items: list[PurchaseItemCreate] = Field(min_length=1, max_length=500)
    notes: OptionalText | None = None

    @model_validator(mode="after")
    def validate_items(self) -> Self:
        variant_ids = [item.variant_id for item in self.items]
        if len(variant_ids) != len(set(variant_ids)):
            raise ValueError("Each product variant may appear only once per purchase.")
        return self


class PurchaseItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    variant_id: int
    product_name: str
    sku: str
    size: str
    color: str
    quantity: int
    unit_cost: Decimal
    line_total: Decimal


class PurchaseRead(BaseModel):
    id: int
    supplier_id: int
    supplier_name: str
    purchase_number: str
    purchase_date: datetime
    status: str
    subtotal: Decimal
    total_amount: Decimal
    notes: str | None
    created_by_id: int | None
    posted_by_id: int | None
    posted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    items: list[PurchaseItemRead]


class PurchaseListResponse(BaseModel):
    items: list[PurchaseRead]
    total: int
    limit: int
    offset: int
