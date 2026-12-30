"""Shared domain constants for LogicLens analytics and patterns."""

from __future__ import annotations

CORE_PATTERNS: tuple[str, ...] = (
    "Arrays",
    "Strings",
    "Linked Lists",
    "Stacks",
    "Queues",
    "Trees",
    "Graphs",
    "Recursion",
    "Sliding Window",
    "Dynamic Programming",
    "Greedy",
    "BFS/DFS",
)

CORE_PATTERNS_LOOKUP: dict[str, str] = {
    pattern.lower(): pattern for pattern in CORE_PATTERNS
}

# Personalized Learning Roadmap: sequential concept progression stages.
ROADMAP_STAGES: tuple[str, ...] = (
    "Basics",
    "Loops",
    "Functions",
    "Strings",
    "Arrays",
    "Hash Maps",
    "Sliding Window",
    "Trees",
    "Graphs",
    "Dynamic Programming",
)

# Each roadmap stage maps onto the core patterns whose mastery feeds its progress.
ROADMAP_STAGE_PATTERNS: dict[str, tuple[str, ...]] = {
    "Basics": ("Arrays",),
    "Loops": ("Arrays",),
    "Functions": ("Recursion",),
    "Strings": ("Strings",),
    "Arrays": ("Arrays", "Linked Lists"),
    "Hash Maps": ("Arrays", "Stacks", "Queues"),
    "Sliding Window": ("Sliding Window",),
    "Trees": ("Trees",),
    "Graphs": ("Graphs", "BFS/DFS"),
    "Dynamic Programming": ("Dynamic Programming", "Greedy"),
}

# Stage unlock/completion thresholds (percent mastery of mapped core patterns).
ROADMAP_UNLOCK_MASTERY_PERCENT: float = 60.0
ROADMAP_COMPLETED_MASTERY_PERCENT: float = 80.0

# Revision Mode flagging thresholds.
REVISION_HINT_USAGE_THRESHOLD: int = 3
REVISION_SLOW_DURATION_SECONDS: int = 1800
REVISION_WEAK_MASTERY_PERCENT: float = 35.0
REVISION_QUEUE_LIMIT: int = 20

# Escape Room reward formula constants (Module 8).
ESCAPE_ROOM_TIME_LIMIT_SECONDS: int = 1800
ESCAPE_ROOM_INITIAL_HINT_TOKENS: int = 3
ESCAPE_ROOM_XP_BASE: int = 300        # multiplied by (1 + world.order_index)
ESCAPE_ROOM_XP_HINT_BONUS: int = 50   # per unused hint token
ESCAPE_ROOM_COINS_BASE: int = 150      # multiplied by (1 + world.order_index)

ESCAPE_ROOM_WORLD_BADGES: dict[str, str] = {
    "ai-research-lab": "Pattern Pioneer",
    "array-island": "Island Survivor",
    "string-forest": "Forest Linguist",
    "tree-heights": "Tree Climber",
    "graph-volcano": "Lava Walker",
    "dp-desert": "Desert Strategist",
    "interview-city": "City Champion",
}

ESCAPE_ROOM_WORLD_TITLES: dict[str, str] = {
    "ai-research-lab": "Pattern Pioneer",
    "array-island": "Array Escapee",
    "string-forest": "String Sage",
    "tree-heights": "Tree Traverser",
    "graph-volcano": "Graph Explorer",
    "dp-desert": "DP Solver",
    "interview-city": "Interview Ready",
}

# Workspace (Module 5) gates and validation allow-lists.
WORKSPACE_EXPLAIN_PASS_THRESHOLD: float = 60.0
WORKSPACE_UNDERSTAND_MIN_FIELD_LENGTH: int = 12
COMPLEXITY_OPTIONS: tuple[str, ...] = (
    "O(1)",
    "O(log n)",
    "O(n)",
    "O(n log n)",
    "O(n^2)",
    "O(n^3)",
    "O(2^n)",
)
DATA_STRUCTURE_OPTIONS: tuple[str, ...] = (
    "Array",
    "String",
    "Hash Map",
    "Set",
    "Stack",
    "Queue",
    "Deque",
    "Linked List",
    "Tree",
    "Graph",
    "Heap",
)

# Beginner (Easy-tier) problem taxonomy for first-year programming students.
BEGINNER_TOPICS: tuple[str, ...] = (
    "Variables and Input/Output",
    "Data Types",
    "Operators",
    "Conditional Statements",
    "Loops",
    "Strings",
    "Lists",
    "Tuples",
    "Sets",
    "Dictionaries",
    "Functions",
    "Basic Recursion",
    "Pattern Printing",
    "Searching",
    "Simple Array Problems",
    "Basic Math Problems",
    "File Handling (basic)",
    "Exception Handling (basic)",
)

BEGINNER_TOPICS_LOOKUP: dict[str, str] = {topic.lower(): topic for topic in BEGINNER_TOPICS}

# Coding Workspace difficulty progression and category taxonomy.
DIFFICULTY_ORDER: tuple[str, ...] = ("beginner", "easy", "medium", "hard")

CODING_CATEGORIES: tuple[str, ...] = (
    "Variables",
    "Input / Output",
    "Operators",
    "Conditions",
    "Loops",
    "Patterns",
    "Functions",
    "Recursion",
    "Lists",
    "Tuples",
    "Dictionaries",
    "Sets",
    "Strings",
    "File Handling",
    "OOP",
    "Exception Handling",
    "Regex",
    "Pandas",
    "NumPy",
    "SQL",
    "DSA",
)

# Beginner topics whose problems are satisfied by straightforward
# input/output/branching explanations — traversal and edge-case language must
# not be required for these when scoring the Understand/Explain gates.
BEGINNER_SIMPLE_TOPICS: tuple[str, ...] = (
    "Variables and Input/Output",
    "Data Types",
    "Operators",
    "Conditional Statements",
    "Basic Math Problems",
    "Tuples",
    "File Handling (basic)",
    "Exception Handling (basic)",
    "Simple Array Problems",
)

# Contextual hint guidance per category, appended to progressive clues so
# hints stay specific to the learner's current problem family.
CATEGORY_HINT_GUIDANCE: dict[str, str] = {
    "Variables and Input/Output": "Name what you read in, and echo the exact requested output format.",
    "Data Types": "State which type each value has before operating on it.",
    "Operators": "Pick the arithmetic/comparison operator that matches the described result.",
    "Conditional Statements": "Decide which branch must run first, and what each branch prints.",
    "Loops": "Choose the loop bounds from the input size, then what changes each iteration.",
    "Patterns": "Find the per-row rule (stars/spaces) before printing anything.",
    "Functions": "Define inputs and return value first; keep printing outside the function.",
    "Recursion": "State the base case, then how each call shrinks toward it.",
    "Lists": "Track indices or build a new list while scanning once.",
    "Tuples": "Tuples are immutable — unpack or rebuild instead of assigning items.",
    "Dictionaries": "Choose the key that makes each lookup one step.",
    "Sets": "Sets remove duplicates; use membership checks instead of scans.",
    "Strings": "Work with slices/counts and handle the empty string case.",
    "File Handling": "Open with the right mode and always close or use a context manager.",
    "OOP": "Decide state (attributes) versus behaviour (methods) before coding.",
    "Exception Handling": "Wrap only the risky line and catch the most specific error.",
    "Regex": "Anchor the pattern and test it against the smallest matching string.",
    "Pandas": "Pick the column-level operation before reaching for loops.",
    "NumPy": "Vectorize the computation instead of looping element-wise.",
    "SQL": "Draft the FROM/WHERE skeleton before adding aggregates.",
    "DSA": "Name the data structure that makes the query or traversal trivial.",
}
# Beginner topics map onto core patterns so roadmap stages, Logic Cards,
# recommendations, and revision keep working for beginner-tier problems.
BEGINNER_TOPIC_TO_PATTERN: dict[str, str] = {
    "Variables and Input/Output": "Arrays",
    "Data Types": "Arrays",
    "Operators": "Arrays",
    "Conditional Statements": "Arrays",
    "Loops": "Arrays",
    "Strings": "Strings",
    "Lists": "Arrays",
    "Tuples": "Arrays",
    "Sets": "Arrays",
    "Dictionaries": "Arrays",
    "Functions": "Recursion",
    "Basic Recursion": "Recursion",
    "Pattern Printing": "Arrays",
    "Searching": "Arrays",
    "Simple Array Problems": "Arrays",
    "Basic Math Problems": "Arrays",
    "File Handling (basic)": "Arrays",
    "Exception Handling (basic)": "Arrays",
}
