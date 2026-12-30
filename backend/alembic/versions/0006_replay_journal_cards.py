"""Add logic card catalog/unlock tables and replay/journal AI summary columns.

Revision ID: 0006_replay_journal_cards
Revises: 0005_workspace_sessions
Create Date: 2026-12-25 14:40:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006_replay_journal_cards"
down_revision: str | Sequence[str] | None = "0005_workspace_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("logic_replays", sa.Column("insight_json", sa.JSON(), nullable=True))
    op.add_column("logic_journals", sa.Column("ai_summary_json", sa.JSON(), nullable=True))

    op.create_table(
        "logic_card_definitions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("pattern_category", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("when_to_use", sa.Text(), nullable=False),
        sa.Column("time_complexity", sa.String(length=64), nullable=False),
        sa.Column("space_complexity", sa.String(length=64), nullable=False),
        sa.Column("common_mistakes", sa.JSON(), nullable=False),
        sa.Column("interview_questions", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="1", nullable=False),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_logic_card_definitions")),
        sa.UniqueConstraint("pattern_category", name=op.f("uq_logic_card_definitions_pattern_category")),
    )
    op.create_index(
        op.f("ix_logic_card_definitions_pattern_category"),
        "logic_card_definitions",
        ["pattern_category"],
        unique=True,
    )

    op.create_table(
        "user_logic_cards",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("card_id", sa.Integer(), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("unlock_reason", sa.String(length=200), nullable=False),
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
            ["card_id"],
            ["logic_card_definitions.id"],
            name=op.f("fk_user_logic_cards_card_id_logic_card_definitions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_logic_cards_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_logic_cards")),
        sa.UniqueConstraint("user_id", "card_id", name=op.f("uq_user_logic_cards_user_id")),
    )
    op.create_index(op.f("ix_user_logic_cards_card_id"), "user_logic_cards", ["card_id"], unique=False)
    op.create_index(op.f("ix_user_logic_cards_user_id"), "user_logic_cards", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_user_logic_cards_user_id"), table_name="user_logic_cards")
    op.drop_index(op.f("ix_user_logic_cards_card_id"), table_name="user_logic_cards")
    op.drop_table("user_logic_cards")

    op.drop_index(
        op.f("ix_logic_card_definitions_pattern_category"),
        table_name="logic_card_definitions",
    )
    op.drop_table("logic_card_definitions")

    op.drop_column("logic_journals", "ai_summary_json")
    op.drop_column("logic_replays", "insight_json")
