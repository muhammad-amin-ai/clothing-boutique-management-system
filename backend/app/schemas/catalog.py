from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
CategoryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Size = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Color = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Barcode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class DepartmentCreate(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: Name
    is_active: bool = True

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return str(value).strip().lower()


class DepartmentUpdate(BaseModel):
    name: Name
    is_active: bool


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CategoryCreate(BaseModel):
    department_id: int = Field(gt=0)
    name: CategoryName
    is_active: bool = True


class CategoryUpdate(BaseModel):
    department_id: int = Field(gt=0)
    name: CategoryName
    is_active: bool


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    department_id: int
    department_code: str
    department_name: str
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductCreate(BaseModel):
    category_id: int = Field(gt=0)
    name: Name
    description: Description | None = None
    is_active: bool = True


class ProductUpdate(BaseModel):
    category_id: int = Field(gt=0)
    name: Name
    description: Description | None = None
    is_active: bool


class ProductVariantCreate(BaseModel):
    size: Size
    color: Color
    sku: Sku
    barcode: Barcode | None = None
    purchase_price: Money
    selling_price: Money
    low_stock_threshold: int = Field(default=0, ge=0, le=1000000)
    is_active: bool = True

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        return str(value).strip().upper()


class ProductVariantUpdate(ProductVariantCreate):
    pass


class ProductVariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    size: str
    color: str
    sku: str
    barcode: str | None
    purchase_price: Decimal
    selling_price: Decimal
    average_cost: Decimal
    low_stock_threshold: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductRead(BaseModel):
    id: int
    category_id: int
    category_name: str
    department_id: int
    department_code: str
    department_name: str
    name: str
    description: str | None
    is_active: bool
    variants: list[ProductVariantRead]
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    items: list[ProductRead]
    total: int
    limit: int
    offset: int
