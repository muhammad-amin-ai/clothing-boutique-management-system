"""Baseline (no tables yet)

Establishes the Alembic revision chain and the ``alembic_version`` table.
Application tables are added by later phases through their own migrations.

Revision ID: 0001
Revises:
Create Date: 2026-09-20
"""
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
