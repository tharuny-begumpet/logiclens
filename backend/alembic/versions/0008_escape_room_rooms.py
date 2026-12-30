"""Extend escape_room_sessions (5-room design), add columns to worlds, and world_unlocks table.

Revision ID: 0008_escape_room_rooms
Revises: 0007_mock_interviews_weekly_reports
Create Date: 2026-12-25 18:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_escape_room_rooms"
down_revision: str | Sequence[str] | None = "0007_mock_interviews_weekly_reports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Drop old 1-3 check constraint on escape_room_sessions and add 1-5 version.
    with op.batch_alter_table("escape_room_sessions") as batch_op:
        #batch_op.drop_constraint("ck_escape_room_sessions_current_stage_range", type_="check")
        batch_op.create_check_constraint(
            "ck_escape_room_sessions_current_stage_range",
            "current_stage >= 1 AND current_stage <= 5",
        )
        batch_op.add_column(sa.Column("current_room", sa.SmallInteger(), server_default="1", nullable=False))
        batch_op.add_column(sa.Column("rooms_state_json", sa.JSON(), nullable=False))
        batch_op.add_column(sa.Column("hints_remaining", sa.SmallInteger(), server_default="3", nullable=False))
        batch_op.add_column(sa.Column("hints_used_json", sa.JSON(), nullable=False))
        batch_op.add_column(sa.Column("rewards_json", sa.JSON(), nullable=False))

    # 2. Add new metadata columns to worlds.
    op.add_column("worlds", sa.Column("rooms_config_json", sa.JSON(), nullable=True))
    op.add_column("worlds", sa.Column("icon", sa.String(length=32), nullable=True))
    op.add_column("worlds", sa.Column("color_theme", sa.String(length=64), nullable=True))

    # 3. Create world_unlocks join table.
    op.create_table(
        "world_unlocks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("world_id", sa.Integer(), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_world_unlocks_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["world_id"], ["worlds.id"],
            name=op.f("fk_world_unlocks_world_id_worlds"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_world_unlocks")),
        sa.UniqueConstraint("user_id", "world_id", name=op.f("uq_world_unlocks_user_id")),
    )
    op.create_index(op.f("ix_world_unlocks_user_id"), "world_unlocks", ["user_id"], unique=False)
    op.create_index(op.f("ix_world_unlocks_world_id"), "world_unlocks", ["world_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_world_unlocks_world_id"), table_name="world_unlocks")
    op.drop_index(op.f("ix_world_unlocks_user_id"), table_name="world_unlocks")
    op.drop_table("world_unlocks")

    op.drop_column("worlds", "color_theme")
    op.drop_column("worlds", "icon")
    op.drop_column("worlds", "rooms_config_json")

    with op.batch_alter_table("escape_room_sessions") as batch_op:
        batch_op.drop_column("rewards_json")
        batch_op.drop_column("hints_used_json")
        batch_op.drop_column("hints_remaining")
        batch_op.drop_column("rooms_state_json")
        batch_op.drop_column("current_room")
        batch_op.drop_constraint("ck_escape_room_sessions_current_stage_range", type_="check")
        batch_op.create_check_constraint(
            "ck_escape_room_sessions_current_stage_range",
            "current_stage >= 1 AND current_stage <= 3",
        )
