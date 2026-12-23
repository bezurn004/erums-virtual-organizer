"""Remove the wrong rows plugin 0.8.0 put in crystal_changes.

0.8.0 took the credits of "9816 credits added to your account." for crystals,
and stored a payment of credits and crystals twice: once from the line with
only the crystals, once from the line with both (issue #41). Every row keeps
the game's line in text, where crystals are a number followed by \\128 (the
gem picture). The messages themselves stay in raw_events.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-23 14:00:00
"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

NOT_CRYSTALS = r"""
DELETE FROM crystal_changes WHERE text IS NOT NULL AND position('\128' IN text) = 0
"""

# The line with only the crystals, when the line with both is there too.
TOLD_TWICE = r"""
DELETE FROM crystal_changes a
USING crystal_changes b
WHERE a.char = b.char
  AND a.credits_change = 0
  AND b.credits_change <> 0
  AND a.crystals_change = b.crystals_change
  AND abs(extract(epoch FROM a.ts - b.ts)) <= 2
"""


def upgrade() -> None:
    op.execute(NOT_CRYSTALS)
    op.execute(TOLD_TWICE)


def downgrade() -> None:
    pass  # the removed rows were wrong; nothing to put back
