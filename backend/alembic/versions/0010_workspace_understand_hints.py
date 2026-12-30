"""Add workspace understand gate and hint tracking; widen stage range to 1-4.

Revision ID: 0010_workspace_understand_hints
Revises: 0009_achievements_titles
Create Date: 2026-12-26 09:30:00.000000

MySQL notes:
- The pre-existing CHECK constraint name on workspace_sessions.current_stage is
  not stable across deployments (single- vs double-prefixed by naming
  conventions), so this migration discovers and drops every CHECK constraint
  whose clause references current_stage before adding the widened 1..4
  constraint under a fresh literal name.
- JSON columns are added nullable, backfilled, and then tightened to NOT NULL so
  existing rows never block the ALTER on MySQL.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_workspace_understand_hints"
down_revision: str | Sequence[str] | None = "0009_achievements_titles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLE = "workspace_sessions"
_NEW_CHECK_NAME = "ck_workspace_sessions_current_stage_range_v4"
_OLD_CHECK_NAME = "ck_workspace_sessions_current_stage_range_v3"


def _current_stage_check_names(conn) -> list[str]:
    """Return CHECK constraint names on the table whose clause touches current_stage."""
    result = conn.execute(
        sa.text(
            "SELECT tc.CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS tc "
            "JOIN information_schema.CHECK_CONSTRAINTS cc "
            "  ON cc.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA "
            " AND cc.CONSTRAINT_NAME = tc.CONSTRAINT_NAME "
            "WHERE tc.CONSTRAINT_SCHEMA = DATABASE() "
            "  AND tc.TABLE_NAME = :table_name "
            "  AND tc.CONSTRAINT_TYPE = 'CHECK' "
            "  AND cc.CHECK_CLAUSE LIKE '%current_stage%'"
        ),
        {"table_name": _TABLE},
    )
    if result is None:  # offline SQL generation returns no result set
        return []
    names = result.scalars().all()
    return [str(name) for name in names]


def _drop_current_stage_checks() -> None:
    try:
        conn = op.get_bind()
    except Exception:  # offline SQL generation: emit name-tolerant drops instead
        op.execute(
            f"ALTER TABLE `{_TABLE}` DROP CHECK `ck_workspace_sessions_current_stage_range`"
        )
        op.execute(
            "ALTER TABLE `workspace_sessions` DROP CHECK "
            "`ck_workspace_sessions_ck_workspace_sessions_current_stage_range`"
        )
        return
    for name in _current_stage_check_names(conn):
        op.execute(f"ALTER TABLE `{_TABLE}` DROP CHECK `{name}`")


def upgrade() -> None:
    _drop_current_stage_checks()
    op.create_check_constraint(
        _NEW_CHECK_NAME,
        _TABLE,
        "current_stage >= 1 AND current_stage <= 4",
    )

    op.add_column(_TABLE, sa.Column("understand_passed", sa.Boolean(), nullable=True))
    op.add_column(_TABLE, sa.Column("understand_json", sa.JSON(), nullable=True))
    op.add_column(_TABLE, sa.Column("hints_used_json", sa.JSON(), nullable=True))

    op.execute(f"UPDATE `{_TABLE}` SET understand_passed = 0 WHERE understand_passed IS NULL")
    op.execute(f"UPDATE `{_TABLE}` SET understand_json = '{{}}' WHERE understand_json IS NULL")
    op.execute(f"UPDATE `{_TABLE}` SET hints_used_json = '[]' WHERE hints_used_json IS NULL")

    op.alter_column(_TABLE, "understand_passed", existing_type=sa.Boolean(), nullable=False, server_default=sa.text("0"))
    op.alter_column(_TABLE, "understand_json", existing_type=sa.JSON(), nullable=False)
    op.alter_column(_TABLE, "hints_used_json", existing_type=sa.JSON(), nullable=False)


def downgrade() -> None:
    op.drop_column(_TABLE, "hints_used_json")
    op.drop_column(_TABLE, "understand_json")
    op.drop_column(_TABLE, "understand_passed")

    conn = op.get_bind()
    for name in _current_stage_check_names(conn):
        op.execute(f"ALTER TABLE `{_TABLE}` DROP CHECK `{name}`")
    op.create_check_constraint(
        _OLD_CHECK_NAME,
        _TABLE,
        "current_stage >= 1 AND current_stage <= 3",
    )
