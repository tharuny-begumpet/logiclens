import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Film, LogOut, Moon, RefreshCw, Sparkles, Sun } from "lucide-react";
import { extractApiError } from "../api/client";
import { getReplay, listReplays } from "../api/replays";
import { AppNav } from "../components/AppNav";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { ReplayDetailResponse, ReplayListResponse } from "../types/reflections";

const STATUS_STYLES: Record<string, string> = {
  completed: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  in_progress: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  abandoned: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

export function ReplaysPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [list, setList] = useState<ReplayListResponse | null>(null);
  const [detail, setDetail] = useState<ReplayDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadReplays = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const response = await listReplays();
      setList(response);
      if (response.items.length > 0) {
        setDetail(await getReplay(response.items[0].id));
      } else {
        setDetail(null);
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load Logic Replays."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadReplays();
  }, [loadReplays]);

  async function handleSelect(replayId: number) {
    setError(null);
    try {
      setDetail(await getReplay(replayId));
    } catch (err) {
      setError(extractApiError(err, "Failed to load that replay."));
    }
  }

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
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Logic Replay Timeline</h1>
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
              onClick={() => void loadReplays()}
              aria-label="Refresh replays"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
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
              onClick={() => void loadReplays()}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {loading || list === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading replays...
          </div>
        ) : list.items.length === 0 ? (
          <div className="flex flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
            <Film className="h-8 w-8 text-slate-400 dark:text-slate-500" />
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
              No Logic Replays yet.
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Solve a problem in the workspace, then generate its replay to see your reasoning
              journey.
            </p>
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <section className="space-y-3 lg:col-span-1">
              {list.items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => void handleSelect(item.id)}
                  className={`w-full rounded-2xl border p-4 text-left transition ${
                    detail?.summary.id === item.id
                      ? "border-indigo-500/50 bg-indigo-500/5"
                      : "border-slate-200 bg-white hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900/80 dark:hover:bg-slate-900"
                  }`}
                >
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">
                    {item.problem_title}
                  </p>
                  <p className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400">
                    <span className="rounded-full bg-indigo-500/10 px-2 py-0.5 text-indigo-700 dark:text-indigo-300">
                      {item.problem_pattern}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 font-semibold capitalize ${
                        STATUS_STYLES[item.status] ?? STATUS_STYLES.in_progress
                      }`}
                    >
                      {item.status.replace("_", " ")}
                    </span>
                    <span>{item.hints_used} hints</span>
                    <span>· {item.duration_seconds ?? 0}s</span>
                  </p>
                </button>
              ))}
            </section>

            <section className="lg:col-span-2">
              {detail && (
                <article className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                      {detail.summary.problem_title}
                    </h2>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {detail.summary.problem_pattern} · {detail.summary.hints_used} hints ·{" "}
                      {detail.summary.duration_seconds ?? 0}s thinking ·{" "}
                      {detail.summary.status.replace("_", " ")}
                    </p>
                  </div>

                  <ol className="relative space-y-4 border-l-2 border-indigo-500/40 pl-6">
                    {detail.steps.map((step) => (
                      <li key={step.order} className="relative">
                        <span className="absolute -left-[31px] flex h-5 w-5 items-center justify-center rounded-full bg-indigo-500 text-[10px] font-bold text-white">
                          {step.order}
                        </span>
                        <p className="text-sm font-semibold text-slate-900 dark:text-white">
                          {step.title}
                        </p>
                        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                          {step.detail}
                        </p>
                      </li>
                    ))}
                  </ol>

                  <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-4">
                    <p className="flex items-center gap-2 text-[11px] font-semibold tracking-wide text-indigo-600 uppercase dark:text-indigo-300">
                      <Sparkles className="h-3.5 w-3.5" />
                      Replay Insight · {detail.insight.source}
                    </p>
                    <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">
                      {detail.insight.message}
                    </p>
                  </div>

                  <ConceptVisualizer
                    hintText={`${detail.summary.problem_pattern} ${detail.summary.problem_title}`}
                    compact
                    label={`Pattern Visualization: ${detail.summary.problem_pattern}`}
                  />
                </article>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
