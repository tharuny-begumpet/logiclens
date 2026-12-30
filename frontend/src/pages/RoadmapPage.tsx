import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Blocks,
  Boxes,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  FileCode2,
  Library,
  Lock,
  LogOut,
  Map as MapIcon,
  Moon,
  Network,
  RefreshCw,
  Sparkles,
  Sun,
  User as UserIcon,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { extractApiError } from "../api/client";
import { getRoadmap } from "../api/learning";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { RoadmapNode, RoadmapResponse } from "../types/problems";

interface CurriculumStage {
  stage: number;
  title: string;
  subtitle: string;
  icon: LucideIcon;
  accent: string;
  topics: string[];
  matchKeywords: string[];
}

const CURRICULUM_STAGES: ReadonlyArray<CurriculumStage> = [
  {
    stage: 1,
    title: "Python Basics",
    subtitle: "Build fluency in core syntax, control flow, and modular functions.",
    icon: Code2,
    accent: "from-indigo-500 to-sky-500",
    topics: [
      "Variables",
      "Data Types",
      "Input/Output",
      "Operators",
      "Conditions",
      "Loops",
      "Functions",
      "Scope",
      "Modules",
    ],
    matchKeywords: [
      "variable",
      "data type",
      "input",
      "output",
      "operator",
      "condition",
      "loop",
      "function",
      "scope",
      "module",
      "basic math",
      "pattern printing",
    ],
  },
  {
    stage: 2,
    title: "Collections",
    subtitle: "Master Python's built-in sequences, mappings, and comprehensions.",
    icon: Boxes,
    accent: "from-violet-500 to-purple-500",
    topics: [
      "Strings",
      "Lists",
      "Tuples",
      "Sets",
      "Dictionaries",
      "Nested Collections",
      "List Comprehensions",
    ],
    matchKeywords: ["string", "list", "tuple", "set", "dictionar", "comprehension", "hash"],
  },
  {
    stage: 3,
    title: "OOP",
    subtitle: "Design clean, extensible systems with object-oriented principles.",
    icon: Blocks,
    accent: "from-emerald-500 to-teal-500",
    topics: [
      "Classes",
      "Objects",
      "Constructors",
      "Inheritance",
      "Polymorphism",
      "Encapsulation",
      "Abstraction",
      "Method Overriding",
    ],
    matchKeywords: ["oop", "class", "object", "inherit", "polymorph", "encapsul", "abstract"],
  },
  {
    stage: 4,
    title: "File Handling",
    subtitle: "Read, transform, persist, and validate structured external data safely.",
    icon: FileCode2,
    accent: "from-amber-500 to-orange-500",
    topics: ["Files", "CSV", "JSON", "Exceptions"],
    matchKeywords: ["file", "csv", "json", "exception", "error"],
  },
  {
    stage: 5,
    title: "Advanced Python",
    subtitle: "Write expressive, idiomatic Python using functional and meta patterns.",
    icon: Sparkles,
    accent: "from-pink-500 to-rose-500",
    topics: [
      "Regex",
      "Lambda",
      "Map",
      "Filter",
      "Reduce",
      "Decorators",
      "Generators",
      "Iterators",
      "Context Managers",
    ],
    matchKeywords: ["regex", "lambda", "map", "filter", "reduce", "decorator", "generator", "iterator", "context"],
  },
  {
    stage: 6,
    title: "Libraries",
    subtitle: "Apply Python across numerical computing, data analysis, plots, and HTTP.",
    icon: Library,
    accent: "from-cyan-500 to-blue-500",
    topics: ["NumPy", "Pandas", "Matplotlib", "Requests"],
    matchKeywords: ["numpy", "pandas", "matplotlib", "requests", "sql", "api"],
  },
  {
    stage: 7,
    title: "DSA",
    subtitle: "Solve interview-grade algorithmic challenges with strong pattern mastery.",
    icon: Network,
    accent: "from-indigo-500 to-fuchsia-500",
    topics: [
      "Arrays",
      "Strings",
      "Searching",
      "Sorting",
      "Stack",
      "Queue",
      "Linked List",
      "Trees",
      "Graphs",
      "Dynamic Programming",
    ],
    matchKeywords: [
      "array",
      "search",
      "sort",
      "stack",
      "queue",
      "linked list",
      "tree",
      "graph",
      "dynamic programming",
      "bfs",
      "dfs",
      "greedy",
      "sliding window",
      "recursion",
    ],
  },
];

const DIFFICULTY_BADGES: Record<string, string> = {
  beginner: "bg-sky-500/15 text-sky-700 dark:text-sky-300",
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

interface ComputedStage extends CurriculumStage {
  matchedNodes: RoadmapNode[];
  completionPercent: number;
  state: "completed" | "unlocked" | "locked";
  linkedProblems: RoadmapNode["problems"];
}

export function RoadmapPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedStages, setExpandedStages] = useState<Record<number, boolean>>({ 1: true, 2: true });

  const loadRoadmap = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setRoadmap(await getRoadmap());
    } catch (err) {
      setError(extractApiError(err, "Failed to load your learning roadmap."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRoadmap();
  }, [loadRoadmap]);

  const stages = useMemo<ComputedStage[]>(() => {
    const nodes = roadmap?.nodes ?? [];
    const results: ComputedStage[] = [];

    for (let i = 0; i < CURRICULUM_STAGES.length; i++) {
      const def = CURRICULUM_STAGES[i];
      const matchedNodes = nodes.filter((node) => {
        const lower = node.topic.toLowerCase();
        return def.matchKeywords.some((kw) => lower.includes(kw));
      });

      const completionPercent =
        matchedNodes.length > 0
          ? Math.round(
              matchedNodes.reduce((sum, n) => sum + n.mastery_percent, 0) / matchedNodes.length
            )
          : 0;

      const problemMap = new Map<number, RoadmapNode["problems"][number]>();
      for (const n of matchedNodes) {
        for (const p of n.problems) {
          problemMap.set(p.id, p);
        }
      }

      const prevStage = i > 0 ? results[i - 1] : null;
      const anyNodeUnlocked = matchedNodes.some((n) => n.state !== "locked");
      const allNodesComplete =
        matchedNodes.length > 0 && matchedNodes.every((n) => n.state === "completed");

      let state: ComputedStage["state"];
      if (allNodesComplete || completionPercent >= 100) {
        state = "completed";
      } else if (i === 0 || anyNodeUnlocked || prevStage?.state === "completed" || (prevStage?.completionPercent ?? 0) >= 60) {
        state = "unlocked";
      } else {
        state = "locked";
      }

      results.push({
        ...def,
        matchedNodes,
        completionPercent,
        state,
        linkedProblems: Array.from(problemMap.values()),
      });
    }
    return results;
  }, [roadmap]);

  const overallPercent = useMemo(() => {
    if (stages.length === 0) return 0;
    return Math.round(stages.reduce((s, st) => s + st.completionPercent, 0) / stages.length);
  }, [stages]);

  const completedStages = stages.filter((s) => s.state === "completed").length;

  function toggleStage(stageNum: number) {
    setExpandedStages((prev) => ({ ...prev, [stageNum]: !prev[stageNum] }));
  }

  function expandAll() {
    const next: Record<number, boolean> = {};
    for (const st of CURRICULUM_STAGES) next[st.stage] = true;
    setExpandedStages(next);
  }

  function collapseAll() {
    setExpandedStages({});
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen w-full bg-slate-50 text-slate-900 transition-colors dark:bg-[#0b0d13] dark:text-slate-100">
      <header className="ll-glass sticky top-0 z-20 border-b border-slate-200/80 dark:border-white/10">
        <div className="flex w-full flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-sm">
              <MapIcon className="h-4 w-4" />
            </div>
            <div>
              <p className="text-[10px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
                LogicLens · Structured Curriculum
              </p>
              <h1 className="text-base font-bold tracking-tight sm:text-lg">
                Learning Roadmap
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="ll-btn-press inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => void loadRoadmap()}
              aria-label="Refresh roadmap"
              className="ll-btn-press inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            </button>
            <Link
              to="/profile"
              className="ll-btn-press inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800 sm:text-sm"
            >
              <UserIcon className="h-4 w-4" />
              Profile
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="ll-btn-press inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 hover:border-rose-500/40 hover:text-rose-600 dark:border-white/10 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-rose-500/40 dark:hover:text-rose-300 sm:text-sm"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        </div>
        <div className="w-full overflow-x-auto px-4 pb-3 sm:px-6 lg:px-8">
          <AppNav />
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl space-y-6 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
        {error && (
          <div
            role="alert"
            className="ll-shake flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void loadRoadmap()}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {/* Overview summary banner */}
        <section className="ll-fade-in rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm dark:border-white/10 dark:bg-slate-900/75 dark:shadow-none">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                7-Stage Python &amp; DSA Mastery Path
              </h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                {completedStages} of {stages.length} stages completed · Overall mastery{" "}
                <span className="font-semibold text-indigo-600 dark:text-indigo-300">
                  {overallPercent}%
                </span>
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={expandAll}
                className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-white/10 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                Expand all
              </button>
              <button
                type="button"
                onClick={collapseAll}
                className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-white/10 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                Collapse all
              </button>
            </div>
          </div>
          <div className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
            <div
              className="ll-progress-bar h-full rounded-full bg-gradient-to-r from-indigo-500 via-violet-500 to-emerald-400"
              style={{ width: `${Math.min(100, Math.max(0, overallPercent))}%` }}
            />
          </div>
        </section>

        {loading && roadmap === null ? (
          <div className="space-y-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="ll-skeleton h-28 rounded-2xl border border-slate-200/70 dark:border-white/10" />
            ))}
          </div>
        ) : (
          <ol className="space-y-4">
            {stages.map((st, idx) => {
              const Icon = st.icon;
              const isOpen = Boolean(expandedStages[st.stage]);
              const isLocked = st.state === "locked";
              const isComplete = st.state === "completed";

              return (
                <li
                  key={st.stage}
                  style={{ animationDelay: `${idx * 45}ms` }}
                  className={`ll-slide-up overflow-hidden rounded-2xl border transition-all duration-200 ${
                    isComplete
                      ? "border-emerald-500/40 bg-white dark:bg-slate-900/80"
                      : isLocked
                        ? "border-slate-200/80 bg-slate-50/80 opacity-80 dark:border-white/10 dark:bg-slate-900/40"
                        : "border-indigo-400/40 bg-white shadow-sm dark:border-indigo-500/35 dark:bg-slate-900/85"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => toggleStage(st.stage)}
                    aria-expanded={isOpen}
                    className="flex w-full flex-wrap items-center justify-between gap-4 p-5 text-left transition hover:bg-slate-50/70 dark:hover:bg-white/[0.02]"
                  >
                    <div className="flex items-center gap-4">
                      <div
                        className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br text-white shadow-sm ${
                          isLocked ? "from-slate-400 to-slate-500" : st.accent
                        }`}
                      >
                        {isLocked ? <Lock className="h-5 w-5" /> : <Icon className="h-5 w-5" />}
                      </div>
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-bold tracking-wider text-indigo-600 uppercase dark:text-indigo-400">
                            Stage {st.stage}
                          </span>
                          <span
                            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                              isComplete
                                ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                                : isLocked
                                  ? "bg-slate-500/15 text-slate-500 dark:text-slate-400"
                                  : "bg-indigo-500/15 text-indigo-700 dark:text-indigo-300"
                            }`}
                          >
                            {isComplete && <CheckCircle2 className="h-3 w-3" />}
                            {isLocked && <Lock className="h-3 w-3" />}
                            {st.state}
                          </span>
                        </div>
                        <h3 className="mt-0.5 text-base font-bold text-slate-900 dark:text-white sm:text-lg">
                          {st.title}
                        </h3>
                        <p className="text-xs text-slate-500 dark:text-slate-400">{st.subtitle}</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-4">
                      <div className="w-32 sm:w-40">
                        <div className="flex items-center justify-between text-[11px] font-semibold">
                          <span className="text-slate-500 dark:text-slate-400">Progress</span>
                          <span className="tabular-nums text-slate-800 dark:text-slate-200">
                            {st.completionPercent}%
                          </span>
                        </div>
                        <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200/80 dark:bg-slate-800">
                          <div
                            className={`ll-progress-bar h-full rounded-full bg-gradient-to-r ${
                              isComplete ? "from-emerald-500 to-teal-400" : isLocked ? "from-slate-400 to-slate-500" : st.accent
                            }`}
                            style={{ width: `${Math.min(100, Math.max(0, st.completionPercent))}%` }}
                          />
                        </div>
                      </div>
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-500 dark:border-white/10 dark:text-slate-400">
                        {isOpen ? (
                          <ChevronDown className="h-4 w-4" />
                        ) : (
                          <ChevronRight className="h-4 w-4" />
                        )}
                      </span>
                    </div>
                  </button>

                  {isOpen && (
                    <div className="ll-fade-in border-t border-slate-100 bg-slate-50/50 px-5 py-5 dark:border-white/10 dark:bg-slate-950/35">
                      <p className="mb-3 text-[11px] font-semibold tracking-wider text-slate-500 uppercase dark:text-slate-400">
                        Core Topics ({st.topics.length})
                      </p>
                      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                        {st.topics.map((topic) => (
                          <div
                            key={topic}
                            className="ll-hover-lift flex items-center justify-between gap-2 rounded-xl border border-slate-200/80 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-700 dark:border-white/10 dark:bg-slate-900/90 dark:text-slate-200"
                          >
                            <span className="flex items-center gap-2">
                              <span
                                className={`h-2 w-2 rounded-full ${
                                  isComplete
                                    ? "bg-emerald-400"
                                    : isLocked
                                      ? "bg-slate-400"
                                      : "bg-indigo-400"
                                }`}
                              />
                              {topic}
                            </span>
                            {isLocked && <Lock className="h-3.5 w-3.5 text-slate-400" />}
                          </div>
                        ))}
                      </div>

                      {st.linkedProblems.length > 0 && (
                        <div className="mt-5">
                          <p className="mb-2.5 text-[11px] font-semibold tracking-wider text-slate-500 uppercase dark:text-slate-400">
                            Practice Problems ({st.linkedProblems.length})
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {st.linkedProblems.slice(0, 12).map((problem) => (
                              <Link
                                key={problem.id}
                                to={isLocked ? "/coding/problems" : `/coding/workspace/${problem.id}`}
                                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium transition ${
                                  isLocked
                                    ? "pointer-events-none border-slate-200 bg-slate-100 text-slate-400 dark:border-white/10 dark:bg-slate-900/50"
                                    : "border-slate-200 bg-white text-slate-700 hover:border-indigo-400/60 hover:text-indigo-600 dark:border-white/10 dark:bg-slate-900 dark:text-slate-200 dark:hover:border-indigo-400/50 dark:hover:text-indigo-300"
                                }`}
                              >
                                <span>{problem.title}</span>
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${
                                    DIFFICULTY_BADGES[problem.difficulty] ?? DIFFICULTY_BADGES.medium
                                  }`}
                                >
                                  {problem.difficulty}
                                </span>
                              </Link>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ol>
        )}
      </main>
    </div>
  );
}
