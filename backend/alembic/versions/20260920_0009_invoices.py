"""Add sale-linked invoices and invoice item snapshots.

Revision ID: 0009
Revises: 0008
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009"
down_revision: Union[str, Sequence[str], None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

invoice_status = sa.Enum("issued", "voided", name="invoice_status")


def upgrade() -> None:
    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("sale_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("invoice_number", sa.String(length=64), nullable=False),
        sa.Column("invoice_date", sa.DateTime(), nullable=False),
        sa.Column("status", invoice_status, server_default="issued", nullable=False),
        sa.Column("subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_total", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_nonnegative"),
        sa.CheckConstraint("discount_total >= 0", name="ck_invoices_discount_nonnegative"),
        sa.CheckConstraint("total_amount >= 0", name="ck_invoices_total_nonnegative"),
        sa.ForeignKeyConstraint(["sale_id"], ["sales.id"], name="fk_invoices_sale_id_sales", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], name="fk_invoices_customer_id_customers", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_invoices_created_by_id_users", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_invoices"),
        sa.UniqueConstraint("invoice_number", name="uq_invoices_invoice_number"),
        sa.UniqueConstraint("sale_id", name="uq_invoices_sale_id"),
        sa.Index("ix_invoices_customer_date", "customer_id", "invoice_date"),
        sa.Index("ix_invoices_date", "invoice_date"),
        sa.Index("ix_invoices_status_date", "status", "invoice_date"),
    )
    op.create_table(
        "invoice_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("sale_item_id", sa.Integer(), nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("product_name", sa.String(length=180), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("size", sa.String(length=32), nullable=False),
        sa.Column("color", sa.String(length=64), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False),
        sa.Column("line_subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        sa.CheckConstraint("unit_price >= 0", name="ck_invoice_items_unit_price_nonnegative"),
        sa.CheckConstraint("discount_amount >= 0", name="ck_invoice_items_discount_nonnegative"),
        sa.CheckConstraint("line_subtotal >= 0", name="ck_invoice_items_subtotal_nonnegative"),
        sa.CheckConstraint("line_total >= 0", name="ck_invoice_items_total_nonnegative"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_invoice_items_invoice_id_invoices", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sale_item_id"], ["sale_items.id"], name="fk_invoice_items_sale_item_id_sale_items", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], name="fk_invoice_items_variant_id_product_variants", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_invoice_items"),
        sa.UniqueConstraint("invoice_id", "sale_item_id", name="uq_invoice_items_invoice_sale_item"),
        sa.Index("ix_invoice_items_invoice", "invoice_id"),
        sa.Index("ix_invoice_items_sale_item", "sale_item_id"),
        sa.Index("ix_invoice_items_variant", "variant_id"),
    )


def downgrade() -> None:
    op.drop_table("invoice_items")
    op.drop_table("invoices")
    invoice_status.drop(op.get_bind(), checkfirst=True)
