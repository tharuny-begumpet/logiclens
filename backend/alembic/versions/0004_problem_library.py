"""Add problem library topic/languages columns and user_problem_status table.

Revision ID: 0004_problem_library
Revises: 0003_dashboard_analytics
Create Date: 2026-12-25 10:12:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004_problem_library"
down_revision: str | Sequence[str] | None = "0003_dashboard_analytics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("problems", sa.Column("topic", sa.String(length=100), server_default="", nullable=False))
    op.add_column("problems", sa.Column("languages", sa.JSON(), nullable=False))
    op.execute("UPDATE problems SET topic = pattern_category WHERE topic = ''")
    op.create_index(op.f("ix_problems_topic"), "problems", ["topic"], unique=False)

    op.create_table(
        "user_problem_status",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "unsolved",
                "in_progress",
                "solved",
                name="problem_status",
                native_enum=False,
                length=16,
            ),
            server_default="unsolved",
            nullable=False,
        ),
        sa.Column("attempts_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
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
            ["problem_id"],
            ["problems.id"],
            name=op.f("fk_user_problem_status_problem_id_problems"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_problem_status_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_problem_status")),
        sa.UniqueConstraint("user_id", "problem_id", name=op.f("uq_user_problem_status_user_id")),
    )
    op.create_index(
        op.f("ix_user_problem_status_problem_id"), "user_problem_status", ["problem_id"], unique=False
    )
    op.create_index(
        op.f("ix_user_problem_status_status"), "user_problem_status", ["status"], unique=False
    )
    op.create_index(
        op.f("ix_user_problem_status_user_id"), "user_problem_status", ["user_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_user_problem_status_user_id"), table_name="user_problem_status")
    op.drop_index(op.f("ix_user_problem_status_status"), table_name="user_problem_status")
    op.drop_index(op.f("ix_user_problem_status_problem_id"), table_name="user_problem_status")
    op.drop_table("user_problem_status")

    op.drop_index(op.f("ix_problems_topic"), table_name="problems")
    op.drop_column("problems", "languages")
    op.drop_column("problems", "topic")
