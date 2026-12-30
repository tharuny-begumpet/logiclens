import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Award, Lock, LogOut, Moon, RefreshCw, Sun } from "lucide-react";
import { extractApiError } from "../api/client";
import { equipTitle, getAchievements } from "../api/gamification";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { AchievementListResponse } from "../types/gamification";

const CATEGORY_ACCENTS: Record<string, string> = {
  milestone: "border-indigo-500/40",
  streak: "border-amber-500/40",
  journal: "border-emerald-500/40",
  collection: "border-sky-500/40",
  interview: "border-violet-500/40",
  escape: "border-rose-500/40",
  custom: "border-slate-400/40",
};

export function AchievementsPage() {
  const { user, refreshUser, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [data, setData] = useState<AchievementListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [equipping, setEquipping] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setData(await getAchievements());
    } catch (err) {
      setError(extractApiError(err, "Failed to load achievements."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleEquip(title: string) {
    setEquipping(title);
    setNotice(null);
    try {
      await equipTitle(title);
      await refreshUser();
      setNotice(`Title equipped: ${title}`);
    } catch (err) {
      setError(extractApiError(err, "Failed to equip the title."));
    } finally {
      setEquipping(null);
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
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Achievements & Titles</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void load()} aria-label="Refresh"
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

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}
        {notice && (
          <p className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
            {notice}
          </p>
        )}

        {loading || data === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading achievements...
          </div>
        ) : (
          <>
            <p className="flex flex-wrap items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
              <Award className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
              {data.unlocked_count} of {data.items.length} achievements unlocked · Active title:
              <span className="font-semibold text-slate-900 dark:text-white">
                {user && "active_title" in user
                  ? ((user as unknown as { active_title?: string | null }).active_title ?? "None equipped")
                  : "None equipped"}
              </span>
            </p>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {data.items.map((achievement) => (
                <article
                  key={achievement.id}
                  className={`flex flex-col gap-2 rounded-2xl border p-5 shadow-sm transition dark:shadow-none ${
                    achievement.unlocked
                      ? `${CATEGORY_ACCENTS[achievement.category] ?? CATEGORY_ACCENTS.custom} bg-gradient-to-br from-indigo-500/10 to-white dark:to-slate-900`
                      : "border-slate-200 bg-slate-100/70 opacity-75 dark:border-slate-800 dark:bg-slate-900/40"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className={`text-3xl ${achievement.unlocked ? "" : "grayscale"}`}>{achievement.icon}</span>
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${
                      achievement.unlocked
                        ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                        : "bg-slate-500/10 text-slate-500 dark:text-slate-400"
                    }`}>
                      {achievement.unlocked ? "Unlocked" : "Locked"}
                    </span>
                  </div>
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white">{achievement.name}</h2>
                  <p className="flex-1 text-xs text-slate-600 dark:text-slate-300">{achievement.description}</p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    Rewards: +{achievement.xp_reward} XP · +{achievement.coin_reward} coins
                    {achievement.title_reward ? ` · Title: ${achievement.title_reward}` : ""}
                  </p>
                  {!achievement.unlocked && (
                    <p className="flex items-center gap-1 text-[11px] text-amber-600 dark:text-amber-300">
                      <Lock className="h-3 w-3" />{achievement.progress_hint}
                    </p>
                  )}
                  {achievement.unlocked && achievement.title_reward && (
                    <button
                      type="button"
                      onClick={() => void handleEquip(achievement.title_reward as string)}
                      disabled={equipping === achievement.title_reward}
                      className="mt-1 inline-flex w-fit items-center rounded-lg bg-indigo-500 px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
                    >
                      {equipping === achievement.title_reward ? "Equipping..." : "Equip Title"}
                    </button>
                  )}
                </article>
              ))}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
