"""Missions read from the station's Mission Board.

A mission is a name at a station. What it offers right now is its description,
which carries amounts and targets: one row per text and character, because the
board may differ between characters.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-30 12:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "missions",
        sa.Column("mission_id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("station_id", sa.Integer, sa.ForeignKey("stations.station_id")),
        sa.Column("place", sa.Text, nullable=False, server_default=""),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("type", sa.Text),
        sa.Column("first_seen_at", TIME, nullable=False),
        sa.Column("last_seen_at", TIME, nullable=False),
        sa.UniqueConstraint(
            "station_id", "place", "name", name="uq_missions", postgresql_nulls_not_distinct=True
        ),
    )
    op.create_table(
        "mission_offers",
        sa.Column("mission_id", sa.Integer, sa.ForeignKey("missions.mission_id"), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("char", sa.Text, nullable=False),
        sa.Column("board_station_id", sa.Integer, sa.ForeignKey("stations.station_id")),
        sa.Column("first_seen_at", TIME, nullable=False),
        sa.Column("last_seen_at", TIME, nullable=False),
        sa.Column("gone_at", TIME),
        sa.PrimaryKeyConstraint("mission_id", "description", "char"),
    )


def downgrade() -> None:
    op.drop_table("mission_offers")
    op.drop_table("missions")
