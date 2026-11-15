"""Add invoice payments and derived payment status fields.

Revision ID: 0010
Revises: 0009
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0010"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

payment_status = sa.Enum("unpaid", "partially_paid", "paid", name="payment_status")
payment_method = sa.Enum("cash", "bank_transfer", "card", "other", name="payment_method")


def upgrade() -> None:
    op.add_column("invoices", sa.Column("payment_status", payment_status, server_default="unpaid", nullable=False))
    op.add_column("invoices", sa.Column("amount_paid", sa.Numeric(precision=12, scale=2), server_default="0.00", nullable=False))
    op.create_index("ix_invoices_payment_status_date", "invoices", ["payment_status", "invoice_date"])
    op.create_check_constraint("ck_invoices_amount_paid_nonnegative", "invoices", "amount_paid >= 0")
    op.create_check_constraint("ck_invoices_amount_paid_not_over_total", "invoices", "amount_paid <= total_amount")

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("payment_date", sa.DateTime(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("payment_method", payment_method, nullable=False),
        sa.Column("reference", sa.String(length=128), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_payments_invoice_id_invoices", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_payments_created_by_id_users", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_payments"),
        sa.Index("ix_payments_invoice_date", "invoice_id", "payment_date"),
        sa.Index("ix_payments_date", "payment_date"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    payment_count = int(bind.execute(sa.text("SELECT COUNT(*) FROM payments")).scalar_one())
    paid_invoice_count = int(
        bind.execute(sa.text("SELECT COUNT(*) FROM invoices WHERE amount_paid > 0")).scalar_one()
    )
    if payment_count or paid_invoice_count:
        raise RuntimeError(
            "Cannot downgrade migration 0010 while payment ledger data exists; export/archive it first."
        )
    op.drop_table("payments")
    op.drop_constraint("ck_invoices_amount_paid_not_over_total", "invoices", type_="check")
    op.drop_constraint("ck_invoices_amount_paid_nonnegative", "invoices", type_="check")
    op.drop_index("ix_invoices_payment_status_date", table_name="invoices")
    op.drop_column("invoices", "amount_paid")
    op.drop_column("invoices", "payment_status")
    payment_method.drop(op.get_bind(), checkfirst=True)
    payment_status.drop(op.get_bind(), checkfirst=True)
