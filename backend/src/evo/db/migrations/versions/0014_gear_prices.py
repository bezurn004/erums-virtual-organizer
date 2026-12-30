"""What each character was charged for ships and equipment, with their standing.

Prices may depend on the standing with the station's faction (issue #78).
raw_events kept every station_info since plugin 0.13.0, so the table is filled
from there: one row per change of price, standing or the game's reason.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-30 10:30:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)

# Items offered at a fixed station that is in stations and gear, as ingest
# stores them; each with the character's newest standing at that moment.
REFILL = """
INSERT INTO gear_prices
    (station_id, item_type_id, char, observed_at, last_seen_at,
     buy_price, buy_crystals, standing, cannot_buy_reason)
WITH sold AS (
    SELECT DISTINCT ON (s.station_id, g.item_type_id, e.char, e.ts)
        s.station_id, g.item_type_id, e.char, e.ts,
        (i.item ->> 'buy_price')::bigint AS buy_price,
        COALESCE((i.item ->> 'buy_crystals')::int, 0) AS buy_crystals,
        (i.item ->> 'cannot_buy_reason')::int AS cannot_buy_reason,
        COALESCE(s.faction_id, f.faction_id) AS faction_id
    FROM raw_events e
    JOIN stations s ON s.station_id = (e.message -> 'payload' ->> 'station_id')::int
    LEFT JOIN factions f ON f.name = s.faction
    CROSS JOIN LATERAL jsonb_array_elements(
        CASE jsonb_typeof(e.message -> 'payload' -> 'gear')
            WHEN 'array' THEN e.message -> 'payload' -> 'gear' ELSE '[]'::jsonb END
    ) AS i(item)
    JOIN gear g ON g.item_type_id = (i.item ->> 'item_type_id')::bigint
    WHERE e.type = 'station_info'
    ORDER BY s.station_id, g.item_type_id, e.char, e.ts, e.id DESC
),
seen AS (
    SELECT sold.*, (
        SELECT c.standing FROM character_standings c
        WHERE c.char = sold.char AND c.faction_id = sold.faction_id AND c.observed_at <= sold.ts
        ORDER BY c.observed_at DESC LIMIT 1
    ) AS standing
    FROM sold
),
changes AS (
    SELECT *, (buy_price, buy_crystals, standing, cannot_buy_reason) IS DISTINCT FROM
        (lag(buy_price) OVER w, lag(buy_crystals) OVER w, lag(standing) OVER w,
         lag(cannot_buy_reason) OVER w) AS changed
    FROM seen
    WINDOW w AS (PARTITION BY station_id, item_type_id, char ORDER BY ts)
),
numbered AS (
    SELECT *, count(*) FILTER (WHERE changed)
        OVER (PARTITION BY station_id, item_type_id, char ORDER BY ts) AS span
    FROM changes
)
SELECT station_id, item_type_id, char, min(ts), max(ts),
    min(buy_price), min(buy_crystals), min(standing), min(cannot_buy_reason)
FROM numbered
GROUP BY station_id, item_type_id, char, span
"""


def upgrade() -> None:
    op.create_table(
        "gear_prices",
        sa.Column("station_id", sa.Integer, sa.ForeignKey("stations.station_id"), nullable=False),
        sa.Column(
            "item_type_id", sa.BigInteger, sa.ForeignKey("gear.item_type_id"), nullable=False
        ),
        sa.Column("char", sa.Text, nullable=False),
        sa.Column("observed_at", TIME, nullable=False),
        sa.Column("last_seen_at", TIME, nullable=False),
        sa.Column("buy_price", sa.BigInteger, nullable=False),
        sa.Column("buy_crystals", sa.Integer, nullable=False, server_default="0"),
        sa.Column("standing", sa.Integer),
        sa.Column("cannot_buy_reason", sa.Integer),
        sa.PrimaryKeyConstraint("station_id", "item_type_id", "char", "observed_at"),
    )
    op.create_index("ix_gear_prices_item", "gear_prices", ["item_type_id"])
    op.execute(REFILL)


def downgrade() -> None:
    op.drop_table("gear_prices")
