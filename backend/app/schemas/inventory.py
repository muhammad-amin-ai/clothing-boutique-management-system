from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.inventory import StockMovementType


class StockMovementCreate(BaseModel):
    movement_type: StockMovementType
    quantity: int = Field(gt=0, le=1_000_000_000)
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    reference_type: str | None = Field(default=None, max_length=64)
    reference_id: str | None = Field(default=None, max_length=128)
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_costing(self):
        if self.movement_type.is_inbound and self.unit_cost is None:
            raise ValueError("Unit cost is required for inbound stock movements.")
        return self


class StockMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    variant_id: int
    purchase_id: int | None
    purchase_item_id: int | None
    sale_id: int | None
    sale_item_id: int | None
    movement_type: StockMovementType
    quantity: int
    unit_cost: Decimal | None
    reference_type: str | None
    reference_id: str | None
    notes: str | None
    created_by_id: int | None
    created_at: datetime


class InventoryItemRead(BaseModel):
    variant_id: int
    product_id: int
    product_name: str
    department_code: str
    department_name: str
    category_name: str
    size: str
    color: str
    sku: str
    barcode: str | None
    purchase_price: Decimal
    selling_price: Decimal
    average_cost: Decimal
    current_stock: int
    low_stock_threshold: int
    is_low_stock: bool
    is_out_of_stock: bool
    is_active: bool


class InventoryListResponse(BaseModel):
    items: list[InventoryItemRead]
    total: int
    limit: int
    offset: int


class InventoryDashboardRead(BaseModel):
    total_variants: int
    total_units: int
    low_stock_variants: int
    out_of_stock_variants: int
    women_units: int
    men_units: int


class InventoryItemDetailRead(InventoryItemRead):
    movements: list[StockMovementRead]
