"""ORM model package exporting all models for Alembic metadata discovery."""

from app.models.achievement import Achievement
from app.models.daily_logic_progress import DailyLogicProgress
from app.models.enums import (
    AIPersona,
    EscapeRoomStatus,
    MockInterviewStatus,
    ProblemDifficulty,
    ProblemStatus,
    ProgrammingLanguage,
    ReplayStatus,
    UserRole,
    WorkspacePersona,
    WorkspaceStatus,
)
from app.models.escape_room_session import EscapeRoomSession
from app.models.learning_memory import LearningMemory
from app.models.logic_card import LogicCard
from app.models.logic_card_definition import LogicCardDefinition
from app.models.logic_dna import LogicDNA
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.password_reset_token import PasswordResetToken
from app.models.problem import Problem
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.models.user_achievement import UserAchievement
from app.models.user_code_item import UserCodeItem
from app.models.user_logic_card import UserLogicCard
from app.models.user_problem_status import UserProblemStatus
from app.models.weekly_progress_report import WeeklyProgressReport
from app.models.world import World
from app.models.world_unlock import WorldUnlock
from app.models.workspace_session import WorkspaceSession
from app.models.mock_interview_session import MockInterviewSession

__all__ = [
    "Achievement",
    "AIPersona",
    "DailyLogicProgress",
    "EscapeRoomSession",
    "EscapeRoomStatus",
    "MockInterviewStatus",
    "LearningMemory",
    "LogicCard",
    "LogicCardDefinition",
    "LogicDNA",
    "LogicJournal",
    "LogicReplay",
    "MockInterviewSession",
    "PasswordResetToken",
    "Problem",
    "ProblemDifficulty",
    "ProblemStatus",
    "ProgrammingLanguage",
    "RefreshToken",
    "ReplayStatus",
    "User",
    "UserRole",
    "UserAchievement",
    "UserCodeItem",
    "UserLogicCard",
    "UserProblemStatus",
    "WeeklyProgressReport",
    "WorkspacePersona",
    "WorkspaceSession",
    "WorkspaceStatus",
    "World",
    "WorldUnlock",
]
