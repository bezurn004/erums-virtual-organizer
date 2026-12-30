"""Ships and equipment, where they are sold, and descriptions of goods.

Filled from now on by the station_info and item_details messages of plugin
0.13.0; nothing older holds them.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-29 19:00:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column("commodities", sa.Column("description", sa.Text))
    op.create_table(
        "gear",
        sa.Column("item_type_id", sa.BigInteger, primary_key=True, autoincrement=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("sortgroup", sa.Text),
        sa.Column("short_desc", sa.Text),
        sa.Column("extended_desc", sa.Text),
        sa.Column("long_desc", sa.Text),
        sa.Column("volume_cu", sa.Float),
        sa.Column("mass_kg", sa.Float),
        sa.Column("icon", sa.Text),
        sa.Column("first_seen", TIME, nullable=False),
        sa.Column("last_seen", TIME, nullable=False),
    )
    op.create_table(
        "gear_offers",
        sa.Column("station_id", sa.Integer, sa.ForeignKey("stations.station_id"), nullable=False),
        sa.Column(
            "item_type_id", sa.BigInteger, sa.ForeignKey("gear.item_type_id"), nullable=False
        ),
        sa.Column("observed_at", TIME, nullable=False),
        sa.Column("last_seen_at", TIME, nullable=False),
        sa.Column("gone_at", TIME),
        sa.Column("buy_price", sa.BigInteger, nullable=False),
        sa.Column("buy_crystals", sa.Integer, nullable=False, server_default="0"),
        sa.Column("locally_produced", sa.Boolean),
        sa.Column("needed_levels", JSONB, nullable=False),
        sa.Column("prereqs", JSONB, nullable=False),
        sa.Column("char", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("station_id", "item_type_id", "observed_at"),
    )
    op.create_index("ix_gear_offers_item", "gear_offers", ["item_type_id"])


def downgrade() -> None:
    op.drop_table("gear_offers")
    op.drop_table("gear")
    op.drop_column("commodities", "description")
