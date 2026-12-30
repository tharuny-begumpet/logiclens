import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LogOut, Moon, RefreshCw, Search, Sun } from "lucide-react";
import { extractApiError } from "../api/client";
import { getProblems } from "../api/problems";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import {
  DIFFICULTY_OPTIONS,
  TOPIC_FILTER_OPTIONS,
  isBeginnerTopic,
  type PaginatedProblemsResponse,
} from "../types/problems";

const DIFFICULTY_BADGES: Record<string, string> = {
  beginner: "bg-sky-500/15 text-sky-700 dark:text-sky-300",
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

export function CodingBankPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();

  const [difficulty, setDifficulty] = useState("");
  const [topic, setTopic] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<PaginatedProblemsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(searchInput.trim()), 350);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    setPage(1);
  }, [difficulty, topic, search]);

  const load = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 12 };
      if (difficulty) params.difficulty = difficulty;
      if (topic) params.topic = topic;
      if (search) params.search = search;
      setData(await getProblems(params));
    } catch (err) {
      setError(extractApiError(err, "Failed to load the problem bank."));
    } finally {
      setLoading(false);
    }
  }, [difficulty, topic, search, page]);

  useEffect(() => {
    void load();
  }, [load]);

  const selectClass =
    "rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:text-sm";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              Coding Workspace · Problem Bank
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Solve Problems</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void load()} aria-label="Refresh"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
              <RefreshCw className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => void logout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 sm:text-sm">
              <LogOut className="h-4 w-4" />Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6"><AppNav /></div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        <section className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          <label className="flex flex-col gap-1 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Difficulty
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className={selectClass}>
              <option value="">All</option>
              {DIFFICULTY_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Category
            <select value={topic} onChange={(e) => setTopic(e.target.value)} className={selectClass}>
              <option value="">All</option>
              {TOPIC_FILTER_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}
            </select>
          </label>
          <label className="relative flex-1 min-w-[220px]">
            <span className="sr-only">Search</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search statements"
              className="w-full rounded-lg border border-slate-200 bg-white py-2 pr-3 pl-9 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:text-sm"
            />
          </label>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            {data ? `${data.total} problem(s)` : ""}
          </span>
        </section>

        {loading || data === null ? (
          <div className="rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading bank...
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {data.items.map((problem) => (
              <article key={problem.id} className="flex flex-col gap-2 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className={`rounded-full px-2.5 py-1 text-[10px] font-semibold capitalize ${DIFFICULTY_BADGES[problem.difficulty] ?? DIFFICULTY_BADGES.easy}`}>
                    {problem.difficulty}
                  </span>
                  <span className="rounded-full bg-indigo-500/10 px-2.5 py-1 text-[10px] font-medium text-indigo-700 dark:text-indigo-300">
                    {problem.pattern_category}
                  </span>
                  {problem.is_custom && (
                    <span className="rounded-full bg-slate-500/10 px-2.5 py-1 text-[10px] font-semibold text-slate-600 dark:text-slate-300">
                      custom
                    </span>
                  )}
                  {isBeginnerTopic(problem.topic) && (
                    <span className="rounded-full bg-sky-500/10 px-2 py-0.5 text-[10px] font-semibold text-sky-700 dark:text-sky-300">
                      beginner-friendly
                    </span>
                  )}
                </div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">{problem.title}</h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">{problem.topic}</p>
                <div className="flex flex-wrap gap-1.5">
                  {problem.tags.slice(0, 5).map((tag) => (
                    <span key={tag} className="rounded-full bg-slate-500/10 px-2 py-0.5 text-[10px] text-slate-600 dark:text-slate-300">
                      {tag}
                    </span>
                  ))}
                </div>
                <Link
                  to={`/coding/workspace/${problem.id}`}
                  className="mt-auto inline-flex w-fit rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400"
                >
                  Open Workspace
                </Link>
              </article>
            ))}
          </div>
        )}

        {data && data.total_pages > 1 && (
          <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
            <span>Page {data.page} of {data.total_pages}</span>
            <span className="flex gap-2">
              <button type="button" disabled={data.page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="rounded-lg border border-slate-200 px-3 py-1.5 font-semibold disabled:opacity-40 dark:border-slate-700">
                Prev
              </button>
              <button type="button" disabled={data.page >= data.total_pages} onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-slate-200 px-3 py-1.5 font-semibold disabled:opacity-40 dark:border-slate-700">
                Next
              </button>
            </span>
          </div>
        )}
      </main>
    </div>
  );
}
