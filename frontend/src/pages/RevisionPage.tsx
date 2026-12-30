import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  History,
  LogOut,
  Moon,
  RefreshCw,
  Sun,
  User as UserIcon,
} from "lucide-react";
import { extractApiError } from "../api/client";
import { getRevisionQueue } from "../api/learning";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import {
  REVISION_REASON_LABELS,
  type RevisionQueueResponse,
} from "../types/problems";

const DIFFICULTY_BADGES: Record<string, string> = {
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

const REASON_PILLS: Record<string, string> = {
  high_hint_usage: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  incorrect_attempts: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
  slow_thinking: "bg-sky-500/15 text-sky-700 dark:text-sky-300",
  weak_topic: "bg-violet-500/15 text-violet-700 dark:text-violet-300",
};

export function RevisionPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [queue, setQueue] = useState<RevisionQueueResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setQueue(await getRevisionQueue());
    } catch (err) {
      setError(extractApiError(err, "Failed to load the revision queue."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              LogicLens · Think Before You Code
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Revision Mode</h1>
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
              onClick={() => void loadQueue()}
              aria-label="Refresh revision queue"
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

      <main className="mx-auto max-w-4xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void loadQueue()}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {loading || queue === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading revision queue...
          </div>
        ) : queue.items.length === 0 ? (
          <div className="flex flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
            <History className="h-8 w-8 text-slate-400 dark:text-slate-500" />
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
              Nothing flagged for revision yet.
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Problems with heavy hint usage, abandoned attempts, slow thinking, or weak topics
              will appear here automatically.
            </p>
          </div>
        ) : (
          <ul className="space-y-4">
            {queue.items.map((item) => (
              <li
                key={item.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                      {item.title}
                    </h2>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {item.topic} · {item.pattern_category} · {item.slug} ·{" "}
                      <span className="capitalize">{item.status.replace("_", " ")}</span>
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${
                      DIFFICULTY_BADGES[item.difficulty] ?? DIFFICULTY_BADGES.medium
                    }`}
                  >
                    {item.difficulty}
                  </span>
                </div>

                <ul className="mt-3 flex flex-wrap gap-2">
                  {item.reasons.map((reason) => (
                    <li
                      key={reason}
                      className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                        REASON_PILLS[reason] ?? "bg-slate-500/10 text-slate-600 dark:text-slate-300"
                      }`}
                    >
                      {REVISION_REASON_LABELS[reason]}
                    </li>
                  ))}
                </ul>

                <div className="mt-4 flex flex-wrap gap-2">
                  <Link
                    to={`/workspace/${item.id}`}
                    className="inline-flex rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400"
                  >
                    Start LogicLens
                  </Link>
                  <Link
                    to="/problems"
                    className="inline-flex rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
                  >
                    View Library
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}
