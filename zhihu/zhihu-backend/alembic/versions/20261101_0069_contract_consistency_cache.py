"""Persist Offer↔contract consistency results so page visits don't re-call the model.

Revision ID: 20261101_0069
Revises: 20260826_0068
"""

from alembic import op
import sqlalchemy as sa


revision = "20261101_0069"
down_revision = "20260826_0068"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "contract_consistency_cache",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cache_key", sa.String(length=64), nullable=False),
        sa.Column("contract_id", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["contract_id"], ["contracts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_contract_consistency_cache_cache_key", "contract_consistency_cache", ["cache_key"], unique=True)
    op.create_index("ix_contract_consistency_cache_contract_id", "contract_consistency_cache", ["contract_id"])


def downgrade() -> None:
    op.drop_table("contract_consistency_cache")
