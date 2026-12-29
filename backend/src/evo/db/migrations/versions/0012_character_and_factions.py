"""Factions, and each character's licences, standings and achievements.

Filled from now on by hello (factions) and the character message of plugin
0.12.0; nothing older holds them.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-29 10:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "factions",
        sa.Column("faction_id", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("full_name", sa.Text),
        sa.Column("description", sa.Text),
    )
    op.create_table(
        "character_licences",
        sa.Column("char", sa.Text, nullable=False),
        sa.Column("licence", sa.Integer, nullable=False),
        sa.Column("observed_at", TIME, nullable=False),
        sa.Column("level", sa.Integer, nullable=False),
        sa.Column("xp", sa.Integer),
        sa.Column("xp_level", sa.Integer),
        sa.Column("xp_next", sa.Integer),
        sa.PrimaryKeyConstraint("char", "licence", "observed_at"),
    )
    op.create_table(
        "character_standings",
        sa.Column("char", sa.Text, nullable=False),
        sa.Column("faction_id", sa.Integer, nullable=False),
        sa.Column("observed_at", TIME, nullable=False),
        sa.Column("standing", sa.Integer, nullable=False),
        sa.Column("word", sa.Text),
        sa.PrimaryKeyConstraint("char", "faction_id", "observed_at"),
    )
    op.create_table(
        "character_achievements",
        sa.Column("char", sa.Text, nullable=False),
        sa.Column("type", sa.Integer, nullable=False),
        sa.Column("level", sa.Integer, nullable=False),
        sa.Column("name", sa.Text),
        sa.Column("title", sa.Text),
        sa.Column("category", sa.Text),
        sa.Column("progress", sa.BigInteger),
        sa.Column("goal", sa.BigInteger),
        sa.PrimaryKeyConstraint("char", "type"),
    )


def downgrade() -> None:
    for table in (
        "character_achievements",
        "character_standings",
        "character_licences",
        "factions",
    ):
        op.drop_table(table)
