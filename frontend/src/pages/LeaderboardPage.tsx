import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Crown, LogOut, Moon, RefreshCw, Sun, Trophy } from "lucide-react";
import { extractApiError } from "../api/client";
import { getLeaderboard } from "../api/gamification";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { LeaderboardResponse, TimeframeValue } from "../types/gamification";

const PODIUM_STYLES = [
  "border-amber-400/60 bg-gradient-to-br from-amber-400/25 to-white dark:to-slate-900",
  "border-slate-400/50 bg-gradient-to-br from-slate-400/20 to-white dark:to-slate-900",
  "border-orange-400/50 bg-gradient-to-br from-orange-400/20 to-white dark:to-slate-900",
];

export function LeaderboardPage() {
  const { user, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [timeframe, setTimeframe] = useState<TimeframeValue>("all_time");
  const [data, setData] = useState<LeaderboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (frame: TimeframeValue) => {
    setError(null);
    setLoading(true);
    try {
      setData(await getLeaderboard(frame, 20));
    } catch (err) {
      setError(extractApiError(err, "Failed to load the leaderboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(timeframe);
  }, [load, timeframe]);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const podium = data?.items.slice(0, 3) ?? [];
  const rest = data?.items.slice(3) ?? [];
  const showOwnBanner = data?.own_rank != null;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              LogicLens · Think Before You Code
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Global Leaderboard</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
              {(["all_time", "weekly"] as TimeframeValue[]).map((frame) => (
                <button
                  key={frame}
                  type="button"
                  onClick={() => setTimeframe(frame)}
                  className={`rounded-md px-3 py-1 text-xs font-semibold transition ${
                    timeframe === frame
                      ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-300"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-400"
                  }`}
                >
                  {frame === "all_time" ? "All-Time" : "Weekly"}
                </button>
              ))}
            </div>
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void load(timeframe)} aria-label="Refresh"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              <RefreshCw className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 transition hover:border-rose-500/40 hover:text-rose-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 sm:text-sm">
              <LogOut className="h-4 w-4" />Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6"><AppNav /></div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        {loading || data === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading leaderboard...
          </div>
        ) : (
          <>
            {podium.length > 0 && (
              <section className="grid gap-4 sm:grid-cols-3">
                {podium.map((entry, index) => (
                  <article key={entry.user_id} className={`rounded-2xl border p-5 text-center shadow-sm dark:shadow-none ${PODIUM_STYLES[index] ?? PODIUM_STYLES[2]}`}>
                    <p className="text-3xl">{index === 0 ? "🥇" : index === 1 ? "🥈" : "🥉"}</p>
                    <p className="mt-2 flex items-center justify-center gap-1 text-sm font-bold text-slate-900 dark:text-white">
                      {index === 0 && <Crown className="h-4 w-4 text-amber-500" />}
                      {entry.display_name}
                    </p>
                    {entry.active_title && (
                      <p className="mt-0.5 text-[11px] font-semibold text-indigo-600 dark:text-indigo-300">
                        {entry.active_title}
                      </p>
                    )}
                    <p className="mt-2 text-2xl font-bold text-indigo-600 dark:text-indigo-300">
                      {entry.xp.toLocaleString()} XP
                    </p>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      {entry.current_streak}-day streak · {entry.problems_solved} solved · {entry.worlds_escaped} escapes
                    </p>
                  </article>
                ))}
              </section>
            )}

            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
                  <thead className="bg-slate-50 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:bg-slate-900 dark:text-slate-400">
                    <tr>
                      <th className="px-4 py-3">Rank</th>
                      <th className="px-4 py-3">Player</th>
                      <th className="px-4 py-3">Title</th>
                      <th className="px-4 py-3">XP</th>
                      <th className="px-4 py-3">Streak</th>
                      <th className="px-4 py-3">Solved</th>
                      <th className="px-4 py-3">Escapes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {[...podium, ...rest].map((entry) => (
                      <tr key={entry.user_id} className={entry.user_id === user?.id ? "bg-indigo-500/5" : undefined}>
                        <td className="px-4 py-3 font-semibold text-slate-500 dark:text-slate-400">#{entry.rank}</td>
                        <td className="px-4 py-3 font-medium text-slate-900 dark:text-white">{entry.display_name}</td>
                        <td className="px-4 py-3 text-xs text-indigo-600 dark:text-indigo-300">{entry.active_title ?? "—"}</td>
                        <td className="px-4 py-3 font-semibold">{entry.xp.toLocaleString()}</td>
                        <td className="px-4 py-3">{entry.current_streak}</td>
                        <td className="px-4 py-3">{entry.problems_solved}</td>
                        <td className="px-4 py-3">{entry.worlds_escaped}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {showOwnBanner && data.own_rank && (
              <aside className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-indigo-500/40 bg-indigo-500/10 px-5 py-4">
                <p className="flex items-center gap-2 text-sm font-semibold text-indigo-700 dark:text-indigo-300">
                  <Trophy className="h-4 w-4" />
                  Your rank: #{data.own_rank.rank} — {data.own_rank.xp.toLocaleString()} XP
                </p>
                <p className="text-xs text-indigo-600/80 dark:text-indigo-300/80">
                  {data.own_rank.problems_solved} solved · {data.own_rank.worlds_escaped} escapes · {data.own_rank.current_streak}-day streak
                </p>
              </aside>
            )}
          </>
        )}
      </main>
    </div>
  );
}
