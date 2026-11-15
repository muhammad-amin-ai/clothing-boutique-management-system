from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class CustomerCreate(BaseModel):
    name: Name
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    address: OptionalText | None = None
    notes: OptionalText | None = None
    is_active: bool = True


class CustomerUpdate(CustomerCreate):
    pass


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    phone: str | None
    email: str | None
    address: str | None
    notes: str | None
    is_walk_in: bool
    is_active: bool
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class CustomerListResponse(BaseModel):
    items: list[CustomerRead]
    total: int
    limit: int
    offset: int


class CustomerHistoryFoundation(BaseModel):
    sales: list[dict] = Field(default_factory=list)
    invoices: list[dict] = Field(default_factory=list)
    purchases: list[dict] = Field(default_factory=list)


class CustomerDetailRead(CustomerRead):
    history: CustomerHistoryFoundation
