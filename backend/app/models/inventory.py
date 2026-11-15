from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class StockMovementType(StrEnum):
    OPENING_STOCK = "opening_stock"
    PURCHASE = "purchase"
    SALE = "sale"
    SALE_RETURN = "sale_return"
    PURCHASE_RETURN = "purchase_return"
    ADJUSTMENT_IN = "adjustment_in"
    ADJUSTMENT_OUT = "adjustment_out"

    @property
    def is_inbound(self) -> bool:
        return self in {
            StockMovementType.OPENING_STOCK,
            StockMovementType.PURCHASE,
            StockMovementType.SALE_RETURN,
            StockMovementType.ADJUSTMENT_IN,
        }


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        Index("ix_stock_movements_variant_created", "variant_id", "created_at"),
        Index("ix_stock_movements_created_at", "created_at"),
        Index("ix_stock_movements_reference", "reference_type", "reference_id"),
        Index("ix_stock_movements_purchase", "purchase_id", "purchase_item_id"),
        Index("ix_stock_movements_sale", "sale_id", "sale_item_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False)
    purchase_id: Mapped[int | None] = mapped_column(ForeignKey("purchases.id", ondelete="RESTRICT"), nullable=True)
    purchase_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("purchase_items.id", ondelete="RESTRICT"), nullable=True
    )
    sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id", ondelete="RESTRICT"), nullable=True)
    sale_item_id: Mapped[int | None] = mapped_column(ForeignKey("sale_items.id", ondelete="RESTRICT"), nullable=True)
    movement_type: Mapped[StockMovementType] = mapped_column(
        SqlEnum(
            StockMovementType,
            name="stock_movement_type",
            values_callable=lambda values: [value.value for value in values],
            native_enum=True,
        ),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    reference_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reference_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    variant: Mapped["ProductVariant"] = relationship(back_populates="stock_movements")
    purchase: Mapped["Purchase | None"] = relationship()
    purchase_item: Mapped["PurchaseItem | None"] = relationship()
    sale: Mapped["Sale | None"] = relationship()
    sale_item: Mapped["SaleItem | None"] = relationship()
    created_by: Mapped["User | None"] = relationship()
