import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Code2,
  LogOut,
  Map as MapIcon,
  Moon,
  RefreshCw,
  Sun,
  User as UserIcon,
} from "lucide-react";
import { extractApiError } from "../api/client";
import {
  getDashboardProgress,
  getDashboardSummary,
  getLogicDna,
  getPatternMastery,
} from "../api/dashboard";
import { AppNav } from "../components/AppNav";
import { DailyChallengeCard } from "../components/dashboard/DailyChallengeCard";
import { DailyInsightBanner } from "../components/dashboard/DailyInsightBanner";
import { DashboardSkeleton } from "../components/dashboard/DashboardSkeleton";
import { KpiCards } from "../components/dashboard/KpiCards";
import { LogicDnaCard } from "../components/dashboard/LogicDnaCard";
import { PatternMasteryCard } from "../components/dashboard/PatternMasteryCard";
import { ProgressChartsCard } from "../components/dashboard/ProgressChartsCard";
import { TopicsAndActivity } from "../components/dashboard/TopicsAndActivity";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type {
  DashboardProgressResponse,
  DashboardSummaryResponse,
  LogicDnaResponse,
  PatternMasteryResponse,
  ProgressRange,
} from "../types/dashboard";

export function DashboardPage() {
  const { user, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [dna, setDna] = useState<LogicDnaResponse | null>(null);
  const [mastery, setMastery] = useState<PatternMasteryResponse | null>(null);
  const [progress, setProgress] = useState<DashboardProgressResponse | null>(null);
  const [range, setRange] = useState<ProgressRange>("7d");

  const [loading, setLoading] = useState(true);
  const [progressLoading, setProgressLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async (selectedRange: ProgressRange) => {
    setError(null);
    setLoading(true);
    try {
      const [summaryRes, dnaRes, masteryRes, progressRes] = await Promise.all([
        getDashboardSummary(),
        getLogicDna(),
        getPatternMastery(),
        getDashboardProgress(selectedRange),
      ]);
      setSummary(summaryRes);
      setDna(dnaRes);
      setMastery(masteryRes);
      setProgress(progressRes);
    } catch (err) {
      setError(extractApiError(err, "Failed to load dashboard analytics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard("7d");
  }, [loadDashboard]);

  async function handleRangeChange(nextRange: ProgressRange) {
    if (nextRange === range) return;
    setRange(nextRange);
    setProgressLoading(true);
    try {
      const progressRes = await getDashboardProgress(nextRange);
      setProgress(progressRes);
    } catch (err) {
      setError(extractApiError(err, "Unable to update progress range."));
    } finally {
      setProgressLoading(false);
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const firstName = user?.full_name.split(" ")[0] ?? "Learner";

  return (
    <div className="min-h-screen w-full bg-slate-50 text-slate-900 transition-colors dark:bg-[#0b0d13] dark:text-slate-100">
      <header className="ll-glass sticky top-0 z-20 border-b border-slate-200/80 dark:border-white/10">
        <div className="flex w-full flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-xs font-extrabold text-white shadow-sm shadow-indigo-500/30">
              LL
            </div>
            <div>
              <p className="text-[10px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
                LogicLens · Think Before You Code
              </p>
              <h1 className="text-base font-bold tracking-tight sm:text-lg">
                Command Center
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
              onClick={() => void loadDashboard(range)}
              aria-label="Refresh dashboard"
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

      <main className="w-full space-y-6 px-4 py-6 sm:px-6 lg:px-8 lg:py-7">
        {/* Hero strip */}
        <section className="ll-fade-in relative overflow-hidden rounded-2xl border border-indigo-200/70 bg-gradient-to-r from-indigo-600 via-violet-600 to-indigo-700 px-6 py-6 text-white shadow-lg shadow-indigo-500/15 dark:border-indigo-400/20 dark:from-indigo-950 dark:via-slate-900 dark:to-violet-950 sm:px-8 sm:py-7">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -top-20 right-10 h-64 w-64 rounded-full bg-white/10 blur-3xl dark:bg-indigo-500/20"
          />
          <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold tracking-[0.16em] text-indigo-100 uppercase dark:text-indigo-300">
                Welcome back, {firstName}
              </p>
              <h2 className="mt-1.5 text-2xl font-bold tracking-tight sm:text-3xl">
                Sharpen your pattern intuition before writing a single line.
              </h2>
              <p className="mt-2 text-sm text-indigo-100/90 dark:text-slate-300">
                Track your Logic DNA, inspect pattern mastery across all 12 core algorithms, and
                jump straight into your workspace or learning roadmap.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Link
                to="/coding"
                className="ll-btn-press inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700 shadow-sm hover:bg-indigo-50 dark:bg-indigo-500 dark:text-white dark:hover:bg-indigo-400"
              >
                <Code2 className="h-4 w-4" />
                Open Workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/roadmap"
                className="ll-btn-press inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white backdrop-blur hover:bg-white/20"
              >
                <MapIcon className="h-4 w-4" />
                View Roadmap
              </Link>
            </div>
          </div>
        </section>

        {error && (
          <div
            role="alert"
            className="ll-shake flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void loadDashboard(range)}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {loading || !summary || !dna || !mastery ? (
          <DashboardSkeleton />
        ) : (
          <div className="space-y-6">
            <KpiCards summary={summary} />

            <div className="grid gap-6 xl:grid-cols-3">
              <DailyInsightBanner insight={summary.daily_ai_insight} />
              <DailyChallengeCard challenge={summary.daily_challenge} />
            </div>

            <div className="grid gap-6 xl:grid-cols-2">
              <LogicDnaCard dna={dna} />
              <PatternMasteryCard mastery={mastery} />
            </div>

            <ProgressChartsCard
              progress={progress}
              range={range}
              loading={progressLoading}
              onRangeChange={(nextRange) => void handleRangeChange(nextRange)}
            />

            <TopicsAndActivity
              strongTopics={summary.strong_topics}
              weakTopics={summary.weak_topics}
              recentActivity={summary.recent_activity}
            />
          </div>
        )}
      </main>
    </div>
  );
}
