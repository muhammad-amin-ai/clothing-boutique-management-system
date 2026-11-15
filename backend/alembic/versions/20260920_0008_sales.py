"""Add transactional sales and sale-linked stock movements.

Revision ID: 0008
Revises: 0007
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

sale_status = sa.Enum("posted", "voided", name="sale_status")


def upgrade() -> None:
    op.create_table(
        "sales",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("sale_number", sa.String(length=64), nullable=False),
        sa.Column("sale_date", sa.DateTime(), nullable=False),
        sa.Column("status", sale_status, server_default="posted", nullable=False),
        sa.Column("subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_total", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("posted_by_id", sa.Integer(), nullable=True),
        sa.Column("posted_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("subtotal >= 0", name="ck_sales_subtotal_nonnegative"),
        sa.CheckConstraint("discount_total >= 0", name="ck_sales_discount_nonnegative"),
        sa.CheckConstraint("total_amount >= 0", name="ck_sales_total_nonnegative"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], name="fk_sales_customer_id_customers", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_sales_created_by_id_users", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["posted_by_id"], ["users.id"], name="fk_sales_posted_by_id_users", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_sales"),
        sa.UniqueConstraint("sale_number", name="uq_sales_sale_number"),
        sa.Index("ix_sales_customer_date", "customer_id", "sale_date"),
        sa.Index("ix_sales_date", "sale_date"),
        sa.Index("ix_sales_status_date", "status", "sale_date"),
    )
    op.create_table(
        "sale_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("sale_id", sa.Integer(), nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False),
        sa.Column("line_subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("cost_snapshot", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_sale_items_quantity_positive"),
        sa.CheckConstraint("unit_price >= 0", name="ck_sale_items_unit_price_nonnegative"),
        sa.CheckConstraint("discount_amount >= 0", name="ck_sale_items_discount_nonnegative"),
        sa.CheckConstraint("line_subtotal >= 0", name="ck_sale_items_subtotal_nonnegative"),
        sa.CheckConstraint("line_total >= 0", name="ck_sale_items_total_nonnegative"),
        sa.CheckConstraint("cost_snapshot >= 0", name="ck_sale_items_cost_snapshot_nonnegative"),
        sa.ForeignKeyConstraint(["sale_id"], ["sales.id"], name="fk_sale_items_sale_id_sales", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], name="fk_sale_items_variant_id_product_variants", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_sale_items"),
        sa.Index("ix_sale_items_sale", "sale_id"),
        sa.Index("ix_sale_items_variant", "variant_id"),
    )
    op.add_column("stock_movements", sa.Column("sale_id", sa.Integer(), nullable=True))
    op.add_column("stock_movements", sa.Column("sale_item_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_stock_movements_sale_id_sales", "stock_movements", "sales", ["sale_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_stock_movements_sale_item_id_sale_items", "stock_movements", "sale_items", ["sale_item_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_stock_movements_sale", "stock_movements", ["sale_id", "sale_item_id"])


def downgrade() -> None:
    op.drop_constraint("fk_stock_movements_sale_item_id_sale_items", "stock_movements", type_="foreignkey")
    op.drop_constraint("fk_stock_movements_sale_id_sales", "stock_movements", type_="foreignkey")
    op.drop_index("ix_stock_movements_sale", table_name="stock_movements")
    op.drop_column("stock_movements", "sale_item_id")
    op.drop_column("stock_movements", "sale_id")
    op.drop_table("sale_items")
    op.drop_table("sales")
    sale_status.drop(op.get_bind(), checkfirst=True)
