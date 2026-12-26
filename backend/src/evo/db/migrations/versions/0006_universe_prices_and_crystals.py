"""Universe-wide best prices and crystals.

best_price_observations gains scope: "system" for the best price in the
system you were in (every row so far), "universe" for the best anywhere
(issue #39). crystal_changes records payments that included crystals, the
game's second currency (issue #41, decision 0018).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-23 11:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "best_price_observations",
        sa.Column("scope", sa.Text(), nullable=False, server_default="system"),
    )
    op.create_table(
        "crystal_changes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("char", sa.Text(), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("crystals_change", sa.Integer(), nullable=False),
        sa.Column("credits_change", sa.BigInteger(), nullable=False),
        sa.Column("station_id", sa.Integer()),
        sa.Column("sector_id", sa.Integer()),
        sa.Column("text", sa.Text()),
        sa.Column("msg_id", sa.Text(), sa.ForeignKey("raw_events.msg_id"), nullable=False),
    )
    op.create_index("ix_crystal_changes_char_ts", "crystal_changes", ["char", "ts"])


def downgrade() -> None:
    op.drop_index("ix_crystal_changes_char_ts", table_name="crystal_changes")
    op.drop_table("crystal_changes")
    op.drop_column("best_price_observations", "scope")
