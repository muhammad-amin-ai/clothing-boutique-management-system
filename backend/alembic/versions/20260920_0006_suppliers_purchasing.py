"""Add suppliers and transactional purchases.

Revision ID: 0006
Revises: 0005
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

purchase_status = sa.Enum("posted", "cancelled", name="purchase_status")


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("contact_person", sa.String(length=160), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_suppliers"),
        sa.UniqueConstraint("name", name="uq_suppliers_name"),
        sa.Index("ix_suppliers_active_name", "is_active", "name"),
    )
    op.create_table(
        "purchases",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("purchase_number", sa.String(length=64), nullable=False),
        sa.Column("purchase_date", sa.DateTime(), nullable=False),
        sa.Column("status", purchase_status, server_default="posted", nullable=False),
        sa.Column("subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("posted_by_id", sa.Integer(), nullable=True),
        sa.Column("posted_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("subtotal >= 0", name="ck_purchases_subtotal_nonnegative"),
        sa.CheckConstraint("total_amount >= 0", name="ck_purchases_total_nonnegative"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], name="fk_purchases_supplier_id_suppliers", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_purchases_created_by_id_users", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["posted_by_id"], ["users.id"], name="fk_purchases_posted_by_id_users", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_purchases"),
        sa.UniqueConstraint("purchase_number", name="uq_purchases_purchase_number"),
        sa.Index("ix_purchases_supplier_date", "supplier_id", "purchase_date"),
        sa.Index("ix_purchases_status_date", "status", "purchase_date"),
    )
    op.create_table(
        "purchase_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("purchase_id", sa.Integer(), nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_items_quantity_positive"),
        sa.CheckConstraint("unit_cost >= 0", name="ck_purchase_items_unit_cost_nonnegative"),
        sa.CheckConstraint("line_total >= 0", name="ck_purchase_items_line_total_nonnegative"),
        sa.ForeignKeyConstraint(["purchase_id"], ["purchases.id"], name="fk_purchase_items_purchase_id_purchases", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], name="fk_purchase_items_variant_id_product_variants", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_purchase_items"),
        sa.Index("ix_purchase_items_purchase", "purchase_id"),
        sa.Index("ix_purchase_items_variant", "variant_id"),
    )
    op.add_column("stock_movements", sa.Column("purchase_id", sa.Integer(), nullable=True))
    op.add_column("stock_movements", sa.Column("purchase_item_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_stock_movements_purchase_id_purchases", "stock_movements", "purchases", ["purchase_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_stock_movements_purchase_item_id_purchase_items", "stock_movements", "purchase_items", ["purchase_item_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_stock_movements_purchase", "stock_movements", ["purchase_id", "purchase_item_id"])


def downgrade() -> None:
    op.drop_constraint("fk_stock_movements_purchase_item_id_purchase_items", "stock_movements", type_="foreignkey")
    op.drop_constraint("fk_stock_movements_purchase_id_purchases", "stock_movements", type_="foreignkey")
    op.drop_index("ix_stock_movements_purchase", table_name="stock_movements")
    op.drop_column("stock_movements", "purchase_item_id")
    op.drop_column("stock_movements", "purchase_id")
    op.drop_table("purchase_items")
    op.drop_table("purchases")
    op.drop_table("suppliers")
    purchase_status.drop(op.get_bind(), checkfirst=True)
