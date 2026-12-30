"""Add dashboard KPI columns on users and daily_logic_progress table.

Revision ID: 0003_dashboard_analytics
Revises: 0002_auth_profile
Create Date: 2026-12-24 20:54:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_dashboard_analytics"
down_revision: str | Sequence[str] | None = "0002_auth_profile"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("xp", sa.Integer(), server_default="0", nullable=False))
    op.add_column("users", sa.Column("coins", sa.Integer(), server_default="0", nullable=False))
    op.add_column(
        "users",
        sa.Column("current_streak", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("longest_streak", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("users", sa.Column("last_active_date", sa.Date(), nullable=True))

    op.create_table(
        "daily_logic_progress",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("progress_date", sa.Date(), nullable=False),
        sa.Column("logic_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("confidence_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("thinking_speed_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("hint_dependency_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("interview_readiness", sa.Float(), server_default="0", nullable=False),
        sa.Column("xp_earned", sa.Integer(), server_default="0", nullable=False),
        sa.Column("coins_earned", sa.Integer(), server_default="0", nullable=False),
        sa.Column("problems_attempted", sa.Integer(), server_default="0", nullable=False),
        sa.Column("problems_completed", sa.Integer(), server_default="0", nullable=False),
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
            ["user_id"],
            ["users.id"],
            name=op.f("fk_daily_logic_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_logic_progress")),
        sa.UniqueConstraint(
            "user_id",
            "progress_date",
            name=op.f("uq_daily_logic_progress_user_id"),
        ),
    )
    op.create_index(
        op.f("ix_daily_logic_progress_progress_date"),
        "daily_logic_progress",
        ["progress_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_daily_logic_progress_user_id"),
        "daily_logic_progress",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_daily_logic_progress_user_id"), table_name="daily_logic_progress")
    op.drop_index(op.f("ix_daily_logic_progress_progress_date"), table_name="daily_logic_progress")
    op.drop_table("daily_logic_progress")

    op.drop_column("users", "last_active_date")
    op.drop_column("users", "longest_streak")
    op.drop_column("users", "current_streak")
    op.drop_column("users", "coins")
    op.drop_column("users", "xp")
