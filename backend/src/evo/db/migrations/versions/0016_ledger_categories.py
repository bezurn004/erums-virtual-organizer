"""What a payment or trade was for, as the plugin tells it from 0.18.0.

Older rows stay empty: the game's messages did not say, and nothing recorded
then tells it.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-31 23:30:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("transactions", sa.Column("category", sa.Text))
    op.add_column("crystal_changes", sa.Column("reason", sa.Text))
    op.add_column("crystal_changes", sa.Column("mission", sa.Text))


def downgrade() -> None:
    op.drop_column("crystal_changes", "mission")
    op.drop_column("crystal_changes", "reason")
    op.drop_column("transactions", "category")
