"""Add variant inventory ledger and weighted-average cost foundation.

Revision ID: 0005
Revises: 0004
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

movement_type = sa.Enum(
    "opening_stock",
    "purchase",
    "sale",
    "sale_return",
    "purchase_return",
    "adjustment_in",
    "adjustment_out",
    name="stock_movement_type",
)


def upgrade() -> None:
    op.add_column(
        "product_variants",
        sa.Column("average_cost", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False),
    )
    op.add_column(
        "product_variants",
        sa.Column("low_stock_threshold", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("movement_type", movement_type, nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("reference_type", sa.String(length=64), nullable=True),
        sa.Column("reference_id", sa.String(length=128), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_stock_movements_quantity_positive"),
        sa.CheckConstraint("unit_cost IS NULL OR unit_cost >= 0", name="ck_stock_movements_unit_cost_nonnegative"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_stock_movements_created_by_id_users", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], name="fk_stock_movements_variant_id_product_variants", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_stock_movements"),
        sa.Index("ix_stock_movements_variant_created", "variant_id", "created_at"),
        sa.Index("ix_stock_movements_reference", "reference_type", "reference_id"),
    )


def downgrade() -> None:
    op.drop_table("stock_movements")
    op.drop_column("product_variants", "low_stock_threshold")
    op.drop_column("product_variants", "average_cost")
