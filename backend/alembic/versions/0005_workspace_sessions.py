"""Add workspace_sessions table and problems.test_cases column.

Revision ID: 0005_workspace_sessions
Revises: 0004_problem_library
Create Date: 2026-12-25 12:25:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005_workspace_sessions"
down_revision: str | Sequence[str] | None = "0004_problem_library"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("problems", sa.Column("test_cases", sa.JSON(), nullable=True))

    op.create_table(
        "workspace_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=False),
        sa.Column("current_stage", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("stage1_unlocked_explain", sa.Boolean(), server_default="0", nullable=False),
        sa.Column("stage2_unlocked", sa.Boolean(), server_default="0", nullable=False),
        sa.Column("stage3_unlocked", sa.Boolean(), server_default="0", nullable=False),
        sa.Column(
            "persona",
            sa.Enum(
                "teacher",
                "interviewer",
                "socratic",
                "game_master",
                name="workspace_persona",
                native_enum=False,
                length=32,
            ),
            server_default="socratic",
            nullable=False,
        ),
        sa.Column("pattern_choice", sa.String(length=100), nullable=True),
        sa.Column("data_structure_choice", sa.String(length=100), nullable=True),
        sa.Column("approach_choice", sa.String(length=200), nullable=True),
        sa.Column("explanation_text", sa.Text(), nullable=True),
        sa.Column("explanation_score_json", sa.JSON(), nullable=True),
        sa.Column("algorithm_steps_json", sa.JSON(), nullable=True),
        sa.Column("pseudocode", sa.Text(), nullable=True),
        sa.Column("time_complexity", sa.String(length=64), nullable=True),
        sa.Column("space_complexity", sa.String(length=64), nullable=True),
        sa.Column("hints_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "language",
            sa.Enum(
                "python",
                "java",
                "c",
                "cpp",
                "javascript",
                name="programming_language",
                native_enum=False,
                length=16,
            ),
            server_default="python",
            nullable=False,
        ),
        sa.Column("last_code", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "in_progress",
                "completed",
                "abandoned",
                name="workspace_status",
                native_enum=False,
                length=20,
            ),
            server_default="in_progress",
            nullable=False,
        ),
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
        sa.CheckConstraint(
            "current_stage >= 1 AND current_stage <= 3",
            name=op.f("ck_workspace_sessions_current_stage_range"),
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name=op.f("fk_workspace_sessions_problem_id_problems"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_workspace_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace_sessions")),
        sa.UniqueConstraint("user_id", "problem_id", name=op.f("uq_workspace_sessions_user_id")),
    )
    op.create_index(
        op.f("ix_workspace_sessions_problem_id"), "workspace_sessions", ["problem_id"], unique=False
    )
    op.create_index(
        op.f("ix_workspace_sessions_status"), "workspace_sessions", ["status"], unique=False
    )
    op.create_index(
        op.f("ix_workspace_sessions_user_id"), "workspace_sessions", ["user_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_workspace_sessions_user_id"), table_name="workspace_sessions")
    op.drop_index(op.f("ix_workspace_sessions_status"), table_name="workspace_sessions")
    op.drop_index(op.f("ix_workspace_sessions_problem_id"), table_name="workspace_sessions")
    op.drop_table("workspace_sessions")

    op.drop_column("problems", "test_cases")
