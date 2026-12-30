import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Circle,
  CircleDot,
  LogOut,
  Moon,
  RefreshCw,
  Search,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { extractApiError } from "../api/client";
import { getRecommendations } from "../api/learning";
import { getProblems } from "../api/problems";
import { AppNav } from "../components/AppNav";
import { RecommendationCard } from "../components/problems/RecommendationCard";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { LANGUAGE_OPTIONS } from "../types/auth";
import {
  DIFFICULTY_OPTIONS,
  PATTERN_OPTIONS,
  PROBLEM_STATUS_OPTIONS,
  TOPIC_FILTER_OPTIONS,
  isBeginnerTopic,
  type PaginatedProblemsResponse,
  type ProblemListItem,
  type RecommendationResponse,
} from "../types/problems";

const DIFFICULTY_BADGES: Record<string, string> = {
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

function StatusIcon({ status }: { status: ProblemListItem["status"] }) {
  if (status === "solved") {
    return <CheckCircle2 className="h-4 w-4 text-emerald-500" aria-label="Solved" />;
  }
  if (status === "in_progress") {
    return <CircleDot className="h-4 w-4 text-amber-500" aria-label="In progress" />;
  }
  return <Circle className="h-4 w-4 text-slate-400 dark:text-slate-500" aria-label="Unsolved" />;
}

export function ProblemsPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [language, setLanguage] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [topic, setTopic] = useState("");
  const [pattern, setPattern] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedProblemsResponse | null>(null);
  const [recommendation, setRecommendation] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [vizPattern, setVizPattern] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(searchInput.trim()), 350);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const loadProblems = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 10 };
      if (language) params.language = language;
      if (difficulty) params.difficulty = difficulty;
      if (topic) params.topic = topic;
      if (pattern) params.pattern = pattern;
      if (statusFilter) params.status = statusFilter;
      if (search) params.search = search;
      const response = await getProblems(params);
      setData(response);
    } catch (err) {
      setError(extractApiError(err, "Failed to load the problem library."));
    } finally {
      setLoading(false);
    }
  }, [language, difficulty, topic, pattern, statusFilter, search, page]);

  const loadRecommendation = useCallback(async () => {
    try {
      setRecommendation(await getRecommendations());
    } catch {
      setRecommendation(null);
    }
  }, []);

  useEffect(() => {
    void loadProblems();
  }, [loadProblems]);

  useEffect(() => {
    void loadRecommendation();
  }, [loadRecommendation]);

  useEffect(() => {
    setPage(1);
  }, [language, difficulty, topic, pattern, statusFilter, search]);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  function resetFilters() {
    setLanguage("");
    setDifficulty("");
    setTopic("");
    setPattern("");
    setStatusFilter("");
    setSearchInput("");
  }

  const selectClass =
    "rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:text-sm";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              LogicLens · Think Before You Code
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Problem Library</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => void loadProblems()}
              aria-label="Refresh problem library"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
            <Link
              to="/profile"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800 sm:text-sm"
            >
              <UserIcon className="h-4 w-4" />
              Profile
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 transition hover:border-rose-500/40 hover:text-rose-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-rose-500/40 dark:hover:text-rose-300 sm:text-sm"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6">
          <AppNav />
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void loadProblems()}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {recommendation && <RecommendationCard recommendation={recommendation} />}

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          <div className="flex flex-wrap items-end gap-3">
            <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Language
              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                className={selectClass}
              >
                <option value="">All</option>
                {LANGUAGE_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Difficulty
              <select
                value={difficulty}
                onChange={(event) => setDifficulty(event.target.value)}
                className={selectClass}
              >
                <option value="">All</option>
                {DIFFICULTY_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Topic
              <select
                value={topic}
                onChange={(event) => setTopic(event.target.value)}
                className={selectClass}
              >
                <option value="">All</option>
                {TOPIC_FILTER_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Pattern
              <select
                value={pattern}
                onChange={(event) => setPattern(event.target.value)}
                className={selectClass}
              >
                <option value="">All</option>
                {PATTERN_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Status
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
                className={selectClass}
              >
                <option value="">All</option>
                {PROBLEM_STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="relative flex-1 min-w-[220px]">
              <span className="sr-only">Search problems</span>
              <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="Search by title, slug, or description"
                className="w-full rounded-lg border border-slate-200 bg-white py-2 pr-3 pl-9 text-xs text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:text-sm"
              />
            </label>
            <button
              type="button"
              onClick={resetFilters}
              className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              Reset
            </button>
          </div>
        </section>

        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          {loading || data === null ? (
            <div className="flex items-center justify-center px-6 py-16 text-sm text-slate-500 dark:text-slate-400">
              Loading problems...
            </div>
          ) : data.items.length === 0 ? (
            <div className="flex flex-col items-center gap-2 px-6 py-16 text-center">
              <BookOpen className="h-8 w-8 text-slate-400 dark:text-slate-500" />
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                No problems match the current filters.
              </p>
              <button
                type="button"
                onClick={resetFilters}
                className="mt-2 rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400"
              >
                Clear filters
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left dark:divide-slate-800">
                <thead className="bg-slate-50 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:bg-slate-900 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Problem</th>
                    <th className="px-4 py-3">Topic</th>
                    <th className="px-4 py-3">Pattern</th>
                    <th className="px-4 py-3">Difficulty</th>
                    <th className="px-4 py-3">Languages</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.items.map((item) => (
                    <tr key={item.id} className="transition hover:bg-slate-50 dark:hover:bg-slate-900/60">
                      <td className="px-4 py-3">
                        <p className="text-sm font-semibold text-slate-900 dark:text-white">
                          {item.title}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">{item.slug}</p>
                      </td>
                      <td className="px-4 py-3 text-sm text-slate-600 dark:text-slate-300">
                        {item.topic}
                      </td>
                      <td className="px-4 py-3">
                        <span className="inline-flex rounded-full bg-indigo-500/10 px-2.5 py-1 text-xs font-medium text-indigo-700 dark:text-indigo-300">
                          {item.pattern_category}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${
                            DIFFICULTY_BADGES[item.difficulty] ?? DIFFICULTY_BADGES.medium
                          }`}
                        >
                          {isBeginnerTopic(item.topic) ? "Beginner · Easy" : item.difficulty}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                        {item.languages.join(", ") || "—"}
                      </td>
                      <td className="px-4 py-3">
                        <span className="inline-flex items-center gap-1.5 text-xs text-slate-600 capitalize dark:text-slate-300">
                          <StatusIcon status={item.status} />
                          {item.status.replace("_", " ")}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            type="button"
                            onClick={() => setVizPattern(item.pattern_category)}
                            className="inline-flex rounded-lg border border-indigo-500/40 bg-indigo-500/10 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-500/20 dark:text-indigo-300"
                            title="Visualize this pattern"
                          >
                            Visualize
                          </button>
                          <Link
                            to={`/workspace/${item.id}`}
                            className="inline-flex rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400"
                          >
                            Start
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {data && data.total_pages > 0 && (
            <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-300">
              <span>
                Page {data.page} of {data.total_pages} · {data.total} problems
              </span>
              <span className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={data.page <= 1}
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-semibold transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Prev
                </button>
                <button
                  type="button"
                  disabled={data.page >= data.total_pages}
                  onClick={() => setPage((current) => current + 1)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-semibold transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </span>
            </div>
          )}
        </section>
      </main>

      {/* Pattern Visualizer slide-over */}
      {vizPattern && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/60 p-4 sm:items-center"
          onClick={() => setVizPattern(null)}
        >
          <div
            className="w-full max-w-3xl rounded-2xl border border-slate-700 bg-[#0d1117] p-5 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between">
              <p className="text-sm font-bold text-white">
                Pattern: <span className="text-indigo-300">{vizPattern}</span>
              </p>
              <button
                type="button"
                onClick={() => setVizPattern(null)}
                aria-label="Close visualizer"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <ConceptVisualizer
              hintText={vizPattern}
              compact={false}
              label={`${vizPattern} — Interactive Pattern Visualization`}
            />
          </div>
        </div>
      )}
    </div>
  );
}
