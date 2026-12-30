"""Initial LogicLens schema (9 core tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-24 10:32:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("student", "mentor", "admin", name="user_role", native_enum=False, length=16),
            server_default="student",
            nullable=False,
        ),
        sa.Column(
            "preferred_language",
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    # 2. worlds
    op.create_table(
        "worlds",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("theme", sa.String(length=64), nullable=False),
        sa.Column("difficulty_tier", sa.String(length=32), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("unlock_criteria", sa.JSON(), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_worlds")),
        sa.UniqueConstraint("order_index", name=op.f("uq_worlds_order_index")),
    )
    op.create_index(op.f("ix_worlds_slug"), "worlds", ["slug"], unique=True)

    # 3. learning_memory
    op.create_table(
        "learning_memory",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("weak_patterns", sa.JSON(), nullable=False),
        sa.Column("strong_patterns", sa.JSON(), nullable=False),
        sa.Column("common_mistakes", sa.JSON(), nullable=False),
        sa.Column("hint_dependency_score", sa.Float(), server_default="0", nullable=False),
        sa.Column(
            "socratic_depth_preference",
            sa.String(length=32),
            server_default="balanced",
            nullable=False,
        ),
        sa.Column("recent_summary", sa.Text(), nullable=True),
        sa.Column("last_session_at", sa.DateTime(timezone=True), nullable=True),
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
            name=op.f("fk_learning_memory_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learning_memory")),
    )
    op.create_index(op.f("ix_learning_memory_user_id"), "learning_memory", ["user_id"], unique=True)

    # 4. logic_dna
    op.create_table(
        "logic_dna",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("pattern_recognition_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("decomposition_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("edge_case_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("complexity_intuition_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("debugging_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("consistency_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("skill_vector", sa.JSON(), nullable=False),
        sa.Column("dominant_archetype", sa.String(length=64), nullable=True),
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
            name=op.f("fk_logic_dna_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_logic_dna")),
    )
    op.create_index(op.f("ix_logic_dna_user_id"), "logic_dna", ["user_id"], unique=True)

    # 5. problems
    op.create_table(
        "problems",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "difficulty",
            sa.Enum(
                "easy",
                "medium",
                "hard",
                name="problem_difficulty",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("pattern_category", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("constraints", sa.JSON(), nullable=False),
        sa.Column("examples", sa.JSON(), nullable=False),
        sa.Column("starter_templates", sa.JSON(), nullable=False),
        sa.Column("expected_complexity", sa.JSON(), nullable=True),
        sa.Column("world_id", sa.Integer(), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("is_published", sa.Boolean(), server_default="0", nullable=False),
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
            ["created_by"],
            ["users.id"],
            name=op.f("fk_problems_created_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["world_id"],
            ["worlds.id"],
            name=op.f("fk_problems_world_id_worlds"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_problems")),
    )
    op.create_index(op.f("ix_problems_created_by"), "problems", ["created_by"], unique=False)
    op.create_index(op.f("ix_problems_difficulty"), "problems", ["difficulty"], unique=False)
    op.create_index(op.f("ix_problems_is_published"), "problems", ["is_published"], unique=False)
    op.create_index(
        op.f("ix_problems_pattern_category"), "problems", ["pattern_category"], unique=False
    )
    op.create_index(op.f("ix_problems_slug"), "problems", ["slug"], unique=True)
    op.create_index(op.f("ix_problems_world_id"), "problems", ["world_id"], unique=False)

    # 6. logic_replays
    op.create_table(
        "logic_replays",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=False),
        sa.Column(
            "language",
            sa.Enum(
                "python",
                "java",
                "c",
                "cpp",
                "javascript",
                name="replay_language",
                native_enum=False,
                length=16,
            ),
            server_default="python",
            nullable=False,
        ),
        sa.Column("stage_reached", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("selected_pattern", sa.String(length=100), nullable=True),
        sa.Column("thinking_explanation", sa.Text(), nullable=True),
        sa.Column("algorithm_steps", sa.JSON(), nullable=True),
        sa.Column("events", sa.JSON(), nullable=False),
        sa.Column("hints_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "in_progress",
                "completed",
                "abandoned",
                name="replay_status",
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
            "stage_reached >= 1 AND stage_reached <= 3",
            name=op.f("ck_logic_replays_stage_reached_range"),
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name=op.f("fk_logic_replays_problem_id_problems"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_logic_replays_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_logic_replays")),
    )
    op.create_index(op.f("ix_logic_replays_problem_id"), "logic_replays", ["problem_id"], unique=False)
    op.create_index(op.f("ix_logic_replays_status"), "logic_replays", ["status"], unique=False)
    op.create_index(op.f("ix_logic_replays_user_id"), "logic_replays", ["user_id"], unique=False)

    # 7. logic_journals
    op.create_table(
        "logic_journals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=True),
        sa.Column("replay_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("entry_text", sa.Text(), nullable=False),
        sa.Column("key_takeaways", sa.JSON(), nullable=False),
        sa.Column("mistakes_noted", sa.JSON(), nullable=False),
        sa.Column("pattern_tags", sa.JSON(), nullable=False),
        sa.Column("confidence_rating", sa.SmallInteger(), nullable=True),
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
            "confidence_rating IS NULL OR (confidence_rating >= 1 AND confidence_rating <= 5)",
            name=op.f("ck_logic_journals_confidence_rating_range"),
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name=op.f("fk_logic_journals_problem_id_problems"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["replay_id"],
            ["logic_replays.id"],
            name=op.f("fk_logic_journals_replay_id_logic_replays"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_logic_journals_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_logic_journals")),
    )
    op.create_index(op.f("ix_logic_journals_problem_id"), "logic_journals", ["problem_id"], unique=False)
    op.create_index(op.f("ix_logic_journals_replay_id"), "logic_journals", ["replay_id"], unique=False)
    op.create_index(op.f("ix_logic_journals_user_id"), "logic_journals", ["user_id"], unique=False)

    # 8. logic_cards
    op.create_table(
        "logic_cards",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=True),
        sa.Column("pattern_category", sa.String(length=100), nullable=False),
        sa.Column("front_prompt", sa.Text(), nullable=False),
        sa.Column("back_insight", sa.Text(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("mastery_level", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ease_factor", sa.Float(), server_default="2.5", nullable=False),
        sa.Column("interval_days", sa.Integer(), server_default="1", nullable=False),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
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
            name=op.f("fk_logic_cards_problem_id_problems"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_logic_cards_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_logic_cards")),
    )
    op.create_index(op.f("ix_logic_cards_next_review_at"), "logic_cards", ["next_review_at"], unique=False)
    op.create_index(
        op.f("ix_logic_cards_pattern_category"), "logic_cards", ["pattern_category"], unique=False
    )
    op.create_index(op.f("ix_logic_cards_problem_id"), "logic_cards", ["problem_id"], unique=False)
    op.create_index(op.f("ix_logic_cards_user_id"), "logic_cards", ["user_id"], unique=False)

    # 9. escape_room_sessions
    op.create_table(
        "escape_room_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("world_id", sa.Integer(), nullable=False),
        sa.Column("problem_id", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "escaped",
                "timed_out",
                "abandoned",
                name="escape_room_status",
                native_enum=False,
                length=20,
            ),
            server_default="active",
            nullable=False,
        ),
        sa.Column("current_stage", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("time_limit_seconds", sa.Integer(), nullable=False),
        sa.Column("time_remaining_seconds", sa.Integer(), nullable=False),
        sa.Column("hints_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("clues_unlocked", sa.JSON(), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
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
        sa.CheckConstraint(
            "current_stage >= 1 AND current_stage <= 3",
            name=op.f("ck_escape_room_sessions_current_stage_range"),
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name=op.f("fk_escape_room_sessions_problem_id_problems"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_escape_room_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["world_id"],
            ["worlds.id"],
            name=op.f("fk_escape_room_sessions_world_id_worlds"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_escape_room_sessions")),
    )
    op.create_index(
        op.f("ix_escape_room_sessions_problem_id"), "escape_room_sessions", ["problem_id"], unique=False
    )
    op.create_index(op.f("ix_escape_room_sessions_status"), "escape_room_sessions", ["status"], unique=False)
    op.create_index(
        op.f("ix_escape_room_sessions_user_id"), "escape_room_sessions", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_escape_room_sessions_world_id"), "escape_room_sessions", ["world_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_escape_room_sessions_world_id"), table_name="escape_room_sessions")
    op.drop_index(op.f("ix_escape_room_sessions_user_id"), table_name="escape_room_sessions")
    op.drop_index(op.f("ix_escape_room_sessions_status"), table_name="escape_room_sessions")
    op.drop_index(op.f("ix_escape_room_sessions_problem_id"), table_name="escape_room_sessions")
    op.drop_table("escape_room_sessions")

    op.drop_index(op.f("ix_logic_cards_user_id"), table_name="logic_cards")
    op.drop_index(op.f("ix_logic_cards_problem_id"), table_name="logic_cards")
    op.drop_index(op.f("ix_logic_cards_pattern_category"), table_name="logic_cards")
    op.drop_index(op.f("ix_logic_cards_next_review_at"), table_name="logic_cards")
    op.drop_table("logic_cards")

    op.drop_index(op.f("ix_logic_journals_user_id"), table_name="logic_journals")
    op.drop_index(op.f("ix_logic_journals_replay_id"), table_name="logic_journals")
    op.drop_index(op.f("ix_logic_journals_problem_id"), table_name="logic_journals")
    op.drop_table("logic_journals")

    op.drop_index(op.f("ix_logic_replays_user_id"), table_name="logic_replays")
    op.drop_index(op.f("ix_logic_replays_status"), table_name="logic_replays")
    op.drop_index(op.f("ix_logic_replays_problem_id"), table_name="logic_replays")
    op.drop_table("logic_replays")

    op.drop_index(op.f("ix_problems_world_id"), table_name="problems")
    op.drop_index(op.f("ix_problems_slug"), table_name="problems")
    op.drop_index(op.f("ix_problems_pattern_category"), table_name="problems")
    op.drop_index(op.f("ix_problems_is_published"), table_name="problems")
    op.drop_index(op.f("ix_problems_difficulty"), table_name="problems")
    op.drop_index(op.f("ix_problems_created_by"), table_name="problems")
    op.drop_table("problems")

    op.drop_index(op.f("ix_logic_dna_user_id"), table_name="logic_dna")
    op.drop_table("logic_dna")

    op.drop_index(op.f("ix_learning_memory_user_id"), table_name="learning_memory")
    op.drop_table("learning_memory")

    op.drop_index(op.f("ix_worlds_slug"), table_name="worlds")
    op.drop_table("worlds")

    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_index(op.f("ix_users_role"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
