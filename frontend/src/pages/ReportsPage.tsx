import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowUpRight,
  BarChart2,
  LogOut,
  Moon,
  RefreshCw,
  Sparkles,
  Sun,
} from "lucide-react";
import { extractApiError } from "../api/client";
import {
  generateWeeklyReport,
  getLatestWeeklyReport,
  listWeeklyReports,
} from "../api/reports";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { WeeklyReportListResponse, WeeklyReportResponse } from "../types/report";

function DeltaChip({ value, label }: { value: number; label: string }) {
  const positive = value >= 0;
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <p className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
        {label}
      </p>
      <p className={`mt-1 text-2xl font-bold ${positive ? "text-emerald-600 dark:text-emerald-300" : "text-rose-600 dark:text-rose-300"}`}>
        {value >= 0 ? "+" : ""}{value.toFixed(1)}
      </p>
    </div>
  );
}

export function ReportsPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [report, setReport] = useState<WeeklyReportResponse | null>(null);
  const [history, setHistory] = useState<WeeklyReportListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLatest = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const [latest, hist] = await Promise.all([
        getLatestWeeklyReport(),
        listWeeklyReports(),
      ]);
      setReport(latest);
      setHistory(hist);
    } catch (err) {
      setError(extractApiError(err, "Failed to load the weekly report."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLatest();
  }, [loadLatest]);

  async function handleGenerate() {
    setError(null);
    setGenerating(true);
    try {
      const freshReport = await generateWeeklyReport();
      setReport(freshReport);
      setHistory(await listWeeklyReports());
    } catch (err) {
      setError(extractApiError(err, "Failed to generate report."));
    } finally {
      setGenerating(false);
    }
  }

  async function handleSelectWeek(reportId: number) {
    const found = history?.items.find((item) => item.id === reportId);
    if (found) setReport(found);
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
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Weekly AI Progress Report</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle color theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void loadLatest()} aria-label="Refresh"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              <RefreshCw className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 transition hover:border-rose-500/40 hover:text-rose-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-rose-500/40 dark:hover:text-rose-300 sm:text-sm">
              <LogOut className="h-4 w-4" />Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6">
          <AppNav />
        </div>
      </header>

      <main className="mx-auto max-w-4xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" onClick={() => void handleGenerate()} disabled={generating}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
              <BarChart2 className="h-4 w-4" />
              {generating ? "Generating..." : "Generate / Refresh Report"}
            </button>
            {history && history.items.length > 1 && (
              <select
                onChange={(e) => void handleSelectWeek(Number(e.target.value))}
                value={report?.id ?? ""}
                className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                {history.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    Week of {item.week_start}
                  </option>
                ))}
              </select>
            )}
          </div>
        </div>

        {loading || report === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading report...
          </div>
        ) : (
          <div className="space-y-5">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <p className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                {report.week_start} → {report.week_end}
              </p>
              <div className="mt-4 grid gap-3 sm:grid-cols-4">
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <p className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Problems Solved</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">{report.problems_solved}</p>
                </div>
                <DeltaChip value={report.logic_score_delta} label="Logic Score Δ" />
                <DeltaChip value={report.confidence_delta} label="Confidence Δ" />
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <p className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Most Improved</p>
                  <p className="mt-1 text-sm font-semibold text-indigo-600 dark:text-indigo-300">{report.most_improved_topic ?? "—"}</p>
                </div>
              </div>
            </div>

            {report.focus_areas.length > 0 && (
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Focus Areas</h2>
                <div className="mt-3 flex flex-wrap gap-2">
                  {report.focus_areas.map((area) => (
                    <div key={area} className="flex items-center gap-2 rounded-xl border border-indigo-500/30 bg-indigo-500/5 px-3 py-2">
                      <span className="text-sm font-medium text-indigo-700 dark:text-indigo-300">{area}</span>
                      <Link to="/revision"
                        className="inline-flex items-center gap-0.5 rounded-lg bg-indigo-500/15 px-2 py-0.5 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-500/25 dark:text-indigo-300">
                        Revision <ArrowUpRight className="h-3 w-3" />
                      </Link>
                      <Link to={`/problems?pattern=${encodeURIComponent(area)}`}
                        className="inline-flex items-center gap-0.5 rounded-lg bg-slate-500/10 px-2 py-0.5 text-[11px] font-semibold text-slate-600 hover:bg-slate-500/20 dark:text-slate-300">
                        Problems <ArrowUpRight className="h-3 w-3" />
                      </Link>
                    </div>
                  ))}
                </div>
              </section>
            )}

            <section className="rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-500/10 to-white p-5 dark:to-slate-900/80">
              <p className="flex items-center gap-2 text-[11px] font-semibold tracking-wide text-indigo-600 uppercase dark:text-indigo-300">
                <Sparkles className="h-3.5 w-3.5" />
                AI Narrative · {report.source}
              </p>
              <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">{report.ai_summary}</p>
              <p className="mt-3 text-[11px] text-slate-500 dark:text-slate-400">
                Activity: {report.replays_count} replay(s) · {report.journals_count} journal entry(s)
              </p>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
