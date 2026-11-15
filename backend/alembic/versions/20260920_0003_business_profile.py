"""Add configurable boutique business profile.

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "business_profiles",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("business_name", sa.String(length=160), nullable=False),
        sa.Column("business_type", sa.String(length=100), nullable=False),
        sa.Column("logo_url", sa.String(length=2048), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("currency", sa.String(length=3), server_default="PKR", nullable=False),
        sa.Column("timezone", sa.String(length=64), server_default="Asia/Karachi", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_business_profiles"),
    )
    # Development seed only: this is editable through the profile API/UI and is
    # not used as a hardcoded business rule anywhere in the application.
    op.execute(
        sa.text(
            "INSERT INTO business_profiles "
            "(id, business_name, business_type, currency, timezone) "
            "VALUES (1, 'Luxe Threads Boutique', 'Clothing Boutique', 'PKR', 'Asia/Karachi')"
        )
    )


def downgrade() -> None:
    op.drop_table("business_profiles")
