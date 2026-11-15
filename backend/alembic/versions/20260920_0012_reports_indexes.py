"""Add indexes used by date-filtered reports.

Revision ID: 0012
Revises: 0011
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0012"
down_revision: Union[str, Sequence[str], None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_customers_created_at", "customers", ["created_at"])
    op.create_index("ix_suppliers_created_at", "suppliers", ["created_at"])
    op.create_index("ix_stock_movements_created_at", "stock_movements", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_stock_movements_created_at", table_name="stock_movements")
    op.drop_index("ix_suppliers_created_at", table_name="suppliers")
    op.drop_index("ix_customers_created_at", table_name="customers")
