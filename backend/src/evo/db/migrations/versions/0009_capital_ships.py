"""Dynamic-economy stations, the sector of a trade, and no capital ships as stations.

Before 0.10.0, docking in a capital ship stored it as a station (issue #42).
Its ID does not follow the station ID formula, so read as one it points at a
system that does not exist; that is how the wrong rows are found. Station 0
(a trade in space) goes the same way. The messages stay in raw_events.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-27 22:30:00
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

# The IDs used as a station that cannot be one. On a new database the systems
# are not loaded yet, and there is nothing to clean up either.
NOT_STATIONS = """
CREATE TEMPORARY TABLE not_stations ON COMMIT DROP AS
SELECT station_id FROM (
    SELECT station_id FROM stations
    UNION SELECT station_id FROM best_price_observations
    UNION SELECT station_id FROM transactions
    UNION SELECT station_id FROM crystal_changes
) used
WHERE station_id IS NOT NULL
  AND EXISTS (SELECT 1 FROM systems)
  AND (
    station_id < 257
    OR (station_id / 256 - 1) / 256 + 1 NOT IN (SELECT system_id FROM systems)
  )
"""

CLEAN_UP = [
    "DELETE FROM price_observations WHERE station_id IN (SELECT station_id FROM not_stations)",
    "DELETE FROM best_price_observations WHERE station_id IN (SELECT station_id FROM not_stations)",
    "DELETE FROM stations WHERE station_id IN (SELECT station_id FROM not_stations)",
    # The trades stay. Their sector is the last one jumped to before them.
    """
    UPDATE transactions t SET station_id = NULL, sector_id = (
        SELECT (e.message -> 'payload' ->> 'to_sector_id')::int
        FROM raw_events e
        WHERE e.type = 'sector_changed' AND e.char = t.char AND e.ts <= t.ts
        ORDER BY e.ts DESC, e.id DESC LIMIT 1
    )
    WHERE station_id IN (SELECT station_id FROM not_stations)
    """,
    "UPDATE crystal_changes SET station_id = NULL"
    " WHERE station_id IN (SELECT station_id FROM not_stations)",
    """
    DELETE FROM sectors
    WHERE EXISTS (SELECT 1 FROM systems) AND system_id NOT IN (SELECT system_id FROM systems)
    """,
]

# The three stations in Latos, where the 0.9.0 probe said so (api-findings
# pattern 18). Any other is marked when you dock there.
KNOWN_DYNAMIC = """
UPDATE stations SET dynamic_economy = true WHERE station_id IN (1839873, 1842689, 1895937)
"""


def upgrade() -> None:
    op.add_column("stations", sa.Column("dynamic_economy", sa.Boolean(), nullable=True))
    op.add_column("transactions", sa.Column("sector_id", sa.Integer(), nullable=True))
    op.execute(NOT_STATIONS)
    for statement in CLEAN_UP:
        op.execute(statement)
    op.execute("DROP TABLE not_stations")
    op.execute(KNOWN_DYNAMIC)


def downgrade() -> None:
    op.drop_column("transactions", "sector_id")
    op.drop_column("stations", "dynamic_economy")
