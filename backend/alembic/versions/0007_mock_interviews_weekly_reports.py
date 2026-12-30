"""Add mock_interview_sessions, weekly_progress_reports, and learning_memory.interview_readiness.

Revision ID: 0007_mock_interviews_weekly_reports
Revises: 0006_replay_journal_cards
Create Date: 2026-12-25 16:50:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_mock_interviews_weekly_reports"
down_revision: str | Sequence[str] | None = "0006_replay_journal_cards"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "learning_memory",
        sa.Column("interview_readiness", sa.Float(), server_default="0", nullable=False),
    )

    op.create_table(
        "mock_interview_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=False),
        sa.Column(
            "persona",
            sa.Enum(
                "teacher", "interviewer", "socratic", "game_master",
                name="workspace_persona", native_enum=False, length=32,
            ),
            server_default="interviewer",
            nullable=False,
        ),
        sa.Column(
            "difficulty",
            sa.Enum(
                "easy", "medium", "hard",
                name="problem_difficulty", native_enum=False, length=16,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "in_progress", "completed", "abandoned",
                name="mock_interview_status", native_enum=False, length=20,
            ),
            server_default="in_progress",
            nullable=False,
        ),
        sa.Column("transcript_json", sa.JSON(), nullable=False),
        sa.Column("scores_json", sa.JSON(), nullable=True),
        sa.Column("readiness_delta", sa.Float(), server_default="0", nullable=False),
        sa.Column("feedback_summary", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            ["problem_id"], ["problems.id"],
            name=op.f("fk_mock_interview_sessions_problem_id_problems"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_mock_interview_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mock_interview_sessions")),
    )
    op.create_index(op.f("ix_mock_interview_sessions_difficulty"), "mock_interview_sessions", ["difficulty"], unique=False)
    op.create_index(op.f("ix_mock_interview_sessions_problem_id"), "mock_interview_sessions", ["problem_id"], unique=False)
    op.create_index(op.f("ix_mock_interview_sessions_status"), "mock_interview_sessions", ["status"], unique=False)
    op.create_index(op.f("ix_mock_interview_sessions_user_id"), "mock_interview_sessions", ["user_id"], unique=False)

    op.create_table(
        "weekly_progress_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("week_end", sa.Date(), nullable=False),
        sa.Column("problems_solved", sa.Integer(), server_default="0", nullable=False),
        sa.Column("replays_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("journals_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("logic_score_delta", sa.Float(), server_default="0", nullable=False),
        sa.Column("confidence_delta", sa.Float(), server_default="0", nullable=False),
        sa.Column("most_improved_topic", sa.String(length=100), nullable=True),
        sa.Column("focus_areas_json", sa.JSON(), nullable=False),
        sa.Column("ai_summary", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=32), server_default="fallback", nullable=False),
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
            name=op.f("fk_weekly_progress_reports_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_weekly_progress_reports")),
        sa.UniqueConstraint("user_id", "week_start", name=op.f("uq_weekly_progress_reports_user_id")),
    )
    op.create_index(op.f("ix_weekly_progress_reports_user_id"), "weekly_progress_reports", ["user_id"], unique=False)
    op.create_index(op.f("ix_weekly_progress_reports_week_start"), "weekly_progress_reports", ["week_start"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_weekly_progress_reports_week_start"), table_name="weekly_progress_reports")
    op.drop_index(op.f("ix_weekly_progress_reports_user_id"), table_name="weekly_progress_reports")
    op.drop_table("weekly_progress_reports")

    op.drop_index(op.f("ix_mock_interview_sessions_user_id"), table_name="mock_interview_sessions")
    op.drop_index(op.f("ix_mock_interview_sessions_status"), table_name="mock_interview_sessions")
    op.drop_index(op.f("ix_mock_interview_sessions_problem_id"), table_name="mock_interview_sessions")
    op.drop_index(op.f("ix_mock_interview_sessions_difficulty"), table_name="mock_interview_sessions")
    op.drop_table("mock_interview_sessions")

    op.drop_column("learning_memory", "interview_readiness")
