"""Coding Workspace: hidden solutions/tags/custom problems, beginner difficulty backfill,
user_code_items, and workspace evaluation status.

Revision ID: 0011_coding_workspace
Revises: 0010_workspace_understand_hints
Create Date: 2026-12-26 14:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_coding_workspace"
down_revision: str | Sequence[str] | None = "0010_workspace_understand_hints"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_BEGINNER_TOPICS = (
    "Variables and Input/Output", "Data Types", "Operators", "Conditional Statements",
    "Loops", "Strings", "Lists", "Tuples", "Sets", "Dictionaries", "Functions",
    "Basic Recursion", "Pattern Printing", "Searching", "Simple Array Problems",
    "Basic Math Problems", "File Handling (basic)", "Exception Handling (basic)",
)


def _topic_predicate() -> str:
    quoted = ",".join(f"'{topic}'" for topic in _BEGINNER_TOPICS)
    return f"topic IN ({quoted})"


def upgrade() -> None:
    op.add_column("problems", sa.Column("solution_code", sa.Text(), nullable=True))
    op.add_column("problems", sa.Column("tags", sa.JSON(), nullable=True))
    op.add_column("problems", sa.Column("is_custom", sa.Boolean(), nullable=True))
    op.execute("UPDATE problems SET tags = '[]' WHERE tags IS NULL")
    op.execute("UPDATE problems SET is_custom = 0 WHERE is_custom IS NULL")
    op.alter_column("problems", "tags", existing_type=sa.JSON(), nullable=False)
    op.alter_column(
        "problems", "is_custom", existing_type=sa.Boolean(), nullable=False, server_default=sa.text("0")
    )
    op.create_index(op.f("ix_problems_is_custom"), "problems", ["is_custom"], unique=False)

    # Promote beginner-taxonomy Easy rows to the new dedicated difficulty tier.
    op.execute(
        "UPDATE problems SET difficulty = 'beginner' "
        f"WHERE difficulty = 'easy' AND {_topic_predicate()}"
    )

    op.add_column("workspace_sessions", sa.Column("evaluation_status", sa.String(length=16), nullable=True))

    op.create_table(
        "user_code_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("language", sa.String(length=16), server_default="python", nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["problem_id"], ["problems.id"],
            name=op.f("fk_user_code_items_problem_id_problems"), ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name=op.f("fk_user_code_items_user_id_users"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_code_items")),
    )
    op.create_index(op.f("ix_user_code_items_kind"), "user_code_items", ["kind"], unique=False)
    op.create_index(op.f("ix_user_code_items_problem_id"), "user_code_items", ["problem_id"], unique=False)
    op.create_index(op.f("ix_user_code_items_user_id"), "user_code_items", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_user_code_items_user_id"), table_name="user_code_items")
    op.drop_index(op.f("ix_user_code_items_problem_id"), table_name="user_code_items")
    op.drop_index(op.f("ix_user_code_items_kind"), table_name="user_code_items")
    op.drop_table("user_code_items")

    op.drop_column("workspace_sessions", "evaluation_status")

    op.execute(
        "UPDATE problems SET difficulty = 'easy' "
        f"WHERE difficulty = 'beginner' AND {_topic_predicate()}"
    )

    op.drop_index(op.f("ix_problems_is_custom"), table_name="problems")
    op.alter_column("problems", "is_custom", existing_type=sa.Boolean(), nullable=True)
    op.alter_column("problems", "tags", existing_type=sa.JSON(), nullable=True)
    op.drop_column("problems", "is_custom")
    op.drop_column("problems", "tags")
    op.drop_column("problems", "solution_code")
