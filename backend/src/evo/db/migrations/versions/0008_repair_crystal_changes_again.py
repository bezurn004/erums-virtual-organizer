"""Remove wrong crystal_changes rows that plugin 0.8.0 added after 0007 ran.

Since this version ingest refuses such rows, so this is needed only once. As in
0007, credits taken for crystals go, and a payment stored twice keeps one row.
Unlike 0007 it takes one row per payment: a kill can pay the same crystals as
the mission bonus that comes with it in the same second. raw_events is untouched.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-24 14:00:00
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

NOT_CRYSTALS = r"""
DELETE FROM crystal_changes WHERE text IS NOT NULL AND position('\128' IN text) = 0
"""

# "2<gem> added ...", stored just before "9,816c + 2<gem> added ...".
TOLD_TWICE = r"""
DELETE FROM crystal_changes WHERE id IN (
  SELECT (
    SELECT a.id FROM crystal_changes a
    WHERE a.char = b.char
      AND a.id < b.id
      AND a.credits_change = 0
      AND a.crystals_change = b.crystals_change
      AND b.ts - a.ts BETWEEN interval '0' AND interval '2 seconds'
    ORDER BY a.id DESC
    LIMIT 1
  )
  FROM crystal_changes b
  WHERE position('c + ' IN b.text) > 0
)
"""


def upgrade() -> None:
    op.execute(NOT_CRYSTALS)
    op.execute(TOLD_TWICE)


def downgrade() -> None:
    pass  # the removed rows were wrong; nothing to put back
