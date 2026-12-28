"""The station of each shortage list, and when it was last seen.

Before 0.10.1 the "reserves running low" lists were stored without their
station (issue #60). raw_events kept every list with its station, so the table
is emptied and filled again from there: one list per change at each station.
Capital ships are left out, as in ingest; migration 0009 removed them from
stations.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-28 01:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

# An empty Lua table arrives as {}, so only filled JSON arrays are lists.
REFILL = """
INSERT INTO desired_items
    (station_id, observed_at, last_seen_at, rank, item_name, msg_id)
WITH lists AS (
    SELECT e.id, e.msg_id, e.ts, s.station_id, e.message -> 'payload' -> 'desired' AS names
    FROM raw_events e
    JOIN stations s ON s.station_id = (e.message -> 'payload' ->> 'station_id')::int
    WHERE e.type = 'station_snapshot'
      AND jsonb_typeof(e.message -> 'payload' -> 'desired') = 'array'
      AND e.message -> 'payload' -> 'desired' <> '[]'::jsonb
      AND COALESCE(e.message -> 'payload' ->> 'dock_kind', 'station') = 'station'
),
changes AS (
    SELECT *, names IS DISTINCT FROM
        lag(names) OVER (PARTITION BY station_id ORDER BY ts, id) AS changed
    FROM lists
),
numbered AS (
    SELECT *, count(*) FILTER (WHERE changed)
        OVER (PARTITION BY station_id ORDER BY ts, id) AS list_no
    FROM changes
),
spans AS (
    SELECT station_id, list_no, max(ts) AS last_seen_at
    FROM numbered GROUP BY station_id, list_no
)
SELECT n.station_id, n.ts, p.last_seen_at, item.rank, item.name, n.msg_id
FROM numbered n
JOIN spans p USING (station_id, list_no)
CROSS JOIN LATERAL jsonb_array_elements_text(n.names) WITH ORDINALITY AS item(name, rank)
WHERE n.changed
ORDER BY n.ts, n.id, item.rank
"""


def upgrade() -> None:
    op.execute("DELETE FROM desired_items")
    op.drop_index("ix_desired_items_time", table_name="desired_items")
    op.add_column(
        "desired_items",
        sa.Column("station_id", sa.Integer(), sa.ForeignKey("stations.station_id"), nullable=False),
    )
    op.add_column(
        "desired_items", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False)
    )
    op.create_index("ix_desired_items_station", "desired_items", ["station_id", "id"])
    op.execute(REFILL)


def downgrade() -> None:
    op.drop_index("ix_desired_items_station", table_name="desired_items")
    op.drop_column("desired_items", "last_seen_at")
    op.drop_column("desired_items", "station_id")
    op.create_index("ix_desired_items_time", "desired_items", ["observed_at"])
