"""Shared filters: one row of preferences per character.

The filters (range, item types, spaces, exclusions) are kept here so the
web UI and the in-game commands use the same ones
(docs/specs/shared-filters.md, decision 0016). A character with no row
uses the defaults. This is the player's own setting, not recorded game
data, and the first table the API writes to.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-20 04:00:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "preferences",
        sa.Column("char", sa.Text(), primary_key=True),
        sa.Column("filters", postgresql.JSONB(), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def downgrade() -> None:
    op.drop_table("preferences")
