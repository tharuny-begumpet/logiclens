"""Shared string enums for LogicLens ORM models."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    MENTOR = "mentor"
    ADMIN = "admin"


class AIPersona(StrEnum):
    SOCRATIC_GUIDE = "socratic_guide"
    STRICT_INTERVIEWER = "strict_interviewer"
    ENCOURAGING_MENTOR = "encouraging_mentor"


class ProgrammingLanguage(StrEnum):
    PYTHON = "python"
    JAVA = "java"
    C = "c"
    CPP = "cpp"
    JAVASCRIPT = "javascript"


class ProblemDifficulty(StrEnum):
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class ProblemStatus(StrEnum):
    UNSOLVED = "unsolved"
    IN_PROGRESS = "in_progress"
    SOLVED = "solved"


class MockInterviewStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class WorkspacePersona(StrEnum):
    TEACHER = "teacher"
    INTERVIEWER = "interviewer"
    SOCRATIC = "socratic"
    GAME_MASTER = "game_master"


class WorkspaceStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class ReplayStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class EscapeRoomStatus(StrEnum):
    ACTIVE = "active"
    ESCAPED = "escaped"
    TIMED_OUT = "timed_out"
    ABANDONED = "abandoned"
