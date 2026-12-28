"""Mark the three Latos stations as dynamic-economy stations.

The first build of 0009 looked for them by the station IDs in the seed list.
Those are wrong for Latos: the seed list calls it system 29, the game 23, and
the plugin's hello message corrects that in the database (issue #42). So find
them by the system's name and their place in it.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-28 02:30:00
"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

# A station that has the seed list's ID for one of them but is somewhere else.
WRONGLY_MARKED = """
UPDATE stations SET dynamic_economy = NULL
WHERE station_id IN (1839873, 1842689, 1895937)
  AND system_id NOT IN (SELECT system_id FROM systems WHERE name = 'Latos')
"""

# C-2, N-2 and N-15, where the 0.9.0 probe said so (api-findings pattern 18).
# Any other station is marked when you dock there.
KNOWN_DYNAMIC = """
UPDATE stations SET dynamic_economy = true
WHERE system_id IN (SELECT system_id FROM systems WHERE name = 'Latos')
  AND (sector_id - 1) % 256 IN (18, 29, 237)
"""


def upgrade() -> None:
    op.execute(WRONGLY_MARKED)
    op.execute(KNOWN_DYNAMIC)


def downgrade() -> None:
    pass  # nothing to put back
