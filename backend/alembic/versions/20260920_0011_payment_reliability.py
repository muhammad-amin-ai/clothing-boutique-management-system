"""Add payment idempotency and reversal support.

Revision ID: 0011
Revises: 0010
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0011"
down_revision: Union[str, Sequence[str], None] = "0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_payments_amount_positive", "payments", type_="check")
    op.create_check_constraint("ck_payments_amount_nonzero", "payments", "amount <> 0")
    op.add_column("payments", sa.Column("idempotency_key", sa.String(length=128), nullable=True))
    op.add_column("payments", sa.Column("is_reversal", sa.Boolean(), server_default=sa.text("0"), nullable=False))
    op.add_column("payments", sa.Column("reversal_of_id", sa.Integer(), nullable=True))
    op.execute(sa.text("UPDATE payments SET idempotency_key = CONCAT('legacy-payment-', id) WHERE idempotency_key IS NULL"))
    op.alter_column("payments", "idempotency_key", existing_type=sa.String(length=128), nullable=False)
    op.create_unique_constraint("uq_payments_idempotency_key", "payments", ["idempotency_key"])
    op.create_unique_constraint("uq_payments_reversal_of_id", "payments", ["reversal_of_id"])
    op.create_foreign_key("fk_payments_reversal_of_id_payments", "payments", "payments", ["reversal_of_id"], ["id"], ondelete="RESTRICT")


def downgrade() -> None:
    bind = op.get_bind()
    reversal_exists = bind.execute(
        sa.text("SELECT 1 FROM payments WHERE is_reversal = 1 OR amount < 0 LIMIT 1")
    ).first()
    if reversal_exists is not None:
        raise RuntimeError(
            "Cannot downgrade migration 0011 while reversal payments exist; reverse or archive them first."
        )
    op.drop_constraint("fk_payments_reversal_of_id_payments", "payments", type_="foreignkey")
    op.drop_constraint("uq_payments_reversal_of_id", "payments", type_="unique")
    op.drop_constraint("uq_payments_idempotency_key", "payments", type_="unique")
    op.drop_column("payments", "reversal_of_id")
    op.drop_column("payments", "is_reversal")
    op.drop_column("payments", "idempotency_key")
    op.drop_constraint("ck_payments_amount_nonzero", "payments", type_="check")
    op.create_check_constraint("ck_payments_amount_positive", "payments", "amount > 0")
