"""Add sale returns and expenses tables.

Revision ID: 0014
Revises: 0013
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0014"
down_revision: Union[str, Sequence[str], None] = "0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

expense_category = sa.Enum(
    "rent",
    "utilities",
    "salaries",
    "maintenance",
    "marketing",
    "packaging",
    "tea_refreshment",
    "other",
    name="expense_category",
)
payment_method = sa.Enum("cash", "bank_transfer", "card", "other", name="payment_method")


def upgrade() -> None:
    # 1. Expenses Table
    op.create_table(
        "expenses",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("category", expense_category, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("payment_method", payment_method, nullable=False),
        sa.Column("reference", sa.String(length=128), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_expenses_amount_positive"),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name="fk_expenses_created_by_id_users", ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_expenses"),
    )
    op.create_index("ix_expenses_expense_date", "expenses", ["expense_date"])
    op.create_index("ix_expenses_category", "expenses", ["category"])
    op.create_index("ix_expenses_created_by_id", "expenses", ["created_by_id"])

    # 2. Sale Returns Table
    op.create_table(
        "sale_returns",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("return_number", sa.String(length=64), nullable=False),
        sa.Column("sale_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("return_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("total_refund_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("refund_method", payment_method, nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("total_refund_amount >= 0", name="ck_sale_returns_refund_nonnegative"),
        sa.ForeignKeyConstraint(
            ["sale_id"], ["sales.id"], name="fk_sale_returns_sale_id_sales", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"], ["customers.id"], name="fk_sale_returns_customer_id_customers", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name="fk_sale_returns_created_by_id_users", ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sale_returns"),
        sa.UniqueConstraint("return_number", name="uq_sale_returns_return_number"),
    )
    op.create_index("ix_sale_returns_return_number", "sale_returns", ["return_number"])
    op.create_index("ix_sale_returns_sale_id", "sale_returns", ["sale_id"])
    op.create_index("ix_sale_returns_customer_id", "sale_returns", ["customer_id"])
    op.create_index("ix_sale_returns_return_date", "sale_returns", ["return_date"])

    # 3. Sale Return Items Table
    op.create_table(
        "sale_return_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("sale_return_id", sa.Integer(), nullable=False),
        sa.Column("sale_item_id", sa.Integer(), nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("refund_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("restock", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_sale_return_items_quantity_positive"),
        sa.CheckConstraint("refund_amount >= 0", name="ck_sale_return_items_refund_nonnegative"),
        sa.ForeignKeyConstraint(
            ["sale_return_id"],
            ["sale_returns.id"],
            name="fk_sale_return_items_sale_return_id_sale_returns",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sale_item_id"],
            ["sale_items.id"],
            name="fk_sale_return_items_sale_item_id_sale_items",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_sale_return_items_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sale_return_items"),
    )
    op.create_index("ix_sale_return_items_return_id", "sale_return_items", ["sale_return_id"])
    op.create_index("ix_sale_return_items_sale_item_id", "sale_return_items", ["sale_item_id"])
    op.create_index("ix_sale_return_items_variant_id", "sale_return_items", ["variant_id"])


def downgrade() -> None:
    op.drop_table("sale_return_items")
    op.drop_table("sale_returns")
    op.drop_table("expenses")
