import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BarChart3, LogOut, Moon, Plus, RefreshCw, Search, Sun, Trash2 } from "lucide-react";
import { extractApiError } from "../api/client";
import {
  createAdminAchievement,
  createAdminProblem,
  deleteAdminProblem,
  getAdminOverview,
  listAdminUsers,
  listProblemsForAdmin,
  updateUserRole,
} from "../api/admin";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { PlatformOverview, UserAdminItem } from "../types/admin";
import type { UserRole } from "../types/auth";
import type { PaginatedProblemsResponse } from "../types/problems";

type Tab = "users" | "problems" | "achievements";

const inputClass =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200";

export function AdminPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [tab, setTab] = useState<Tab>("users");
  const [overview, setOverview] = useState<PlatformOverview | null>(null);
  const [users, setUsers] = useState<UserAdminItem[]>([]);
  const [problems, setProblems] = useState<PaginatedProblemsResponse | null>(null);
  const [userSearch, setUserSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [newProblemSlug, setNewProblemSlug] = useState("");
  const [newProblemTitle, setNewProblemTitle] = useState("");
  const [newProblemPattern, setNewProblemPattern] = useState("Arrays");
  const [newProblemTopic, setNewProblemTopic] = useState("Arrays");
  const [newProblemDescription, setNewProblemDescription] = useState("");

  const [newAchievementSlug, setNewAchievementSlug] = useState("");
  const [newAchievementName, setNewAchievementName] = useState("");
  const [newAchievementCategory, setNewAchievementCategory] = useState("milestone");
  const [newAchievementIcon, setNewAchievementIcon] = useState("🏅");
  const [newAchievementDescription, setNewAchievementDescription] = useState("");

  const loadAll = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const [ov, ul, pr] = await Promise.all([
        getAdminOverview(),
        listAdminUsers(),
        listProblemsForAdmin(),
      ]);
      setOverview(ov);
      setUsers(ul.items);
      setProblems(pr);
    } catch (err) {
      setError(extractApiError(err, "Failed to load admin data."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleRoleChange(userId: number, role: UserRole) {
    setError(null);
    setNotice(null);
    try {
      await updateUserRole(userId, role);
      setUsers((current) => current.map((u) => (u.id === userId ? { ...u, role } : u)));
      setNotice(`Role updated for user #${userId}.`);
    } catch (err) {
      setError(extractApiError(err, "Failed to update the role."));
    }
  }

  async function handleCreateProblem() {
    setError(null);
    setNotice(null);
    try {
      await createAdminProblem({
        slug: newProblemSlug,
        title: newProblemTitle,
        difficulty: "easy",
        pattern_category: newProblemPattern,
        topic: newProblemTopic,
        languages: ["python"],
        description: newProblemDescription,
        is_published: true,
      });
      setNewProblemSlug("");
      setNewProblemTitle("");
      setNewProblemDescription("");
      setNotice("Problem created.");
      setProblems(await listProblemsForAdmin());
    } catch (err) {
      setError(extractApiError(err, "Failed to create the problem."));
    }
  }

  async function handleDeleteProblem(problemId: number) {
    try {
      await deleteAdminProblem(problemId);
      setProblems(await listProblemsForAdmin());
      setNotice("Problem deleted.");
    } catch (err) {
      setError(extractApiError(err, "Failed to delete the problem."));
    }
  }

  async function handleCreateAchievement() {
    setError(null);
    setNotice(null);
    try {
      await createAdminAchievement({
        slug: newAchievementSlug,
        name: newAchievementName,
        description: newAchievementDescription,
        category: newAchievementCategory,
        icon: newAchievementIcon,
        criteria_json: { type: "problems_solved", threshold: 1 },
      });
      setNewAchievementSlug("");
      setNewAchievementName("");
      setNewAchievementDescription("");
      setNotice("Achievement created.");
    } catch (err) {
      setError(extractApiError(err, "Failed to create the achievement."));
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const kpiCards = overview
    ? [
        { label: "Users", value: overview.total_users },
        { label: "Problems", value: overview.total_problems },
        { label: "Replays", value: overview.total_replays },
        { label: "Interviews", value: overview.total_interviews },
        { label: "Escapes", value: overview.total_escapes },
        { label: "Active (7d)", value: overview.active_users_this_week },
      ]
    : [];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              LogicLens · Admin Panel
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Platform Administration</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void loadAll()} aria-label="Refresh"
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

        {loading || overview === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading admin data...
          </div>
        ) : (
          <>
            <section className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {kpiCards.map(({ label, value }) => (
                <div key={label} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <p className="flex items-center gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                    <BarChart3 className="h-3 w-3" />{label}
                  </p>
                  <p className="mt-1 text-2xl font-bold text-indigo-600 dark:text-indigo-300">{value}</p>
                </div>
              ))}
            </section>

            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
              {(["users", "problems", "achievements"] as Tab[]).map((t) => (
                <button key={t} type="button" onClick={() => setTab(t)}
                  className={`rounded-md px-3 py-1 text-xs font-semibold capitalize transition ${
                    tab === t
                      ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-300"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-400"
                  }`}>
                  {t}
                </button>
              ))}
            </div>

            {tab === "users" && (
              <section className="space-y-3">
                <label className="relative block max-w-sm">
                  <span className="sr-only">Search users</span>
                  <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input type="search" value={userSearch}
                    onChange={(event) => setUserSearch(event.target.value)}
                    placeholder="Search users"
                    className={`${inputClass} pl-9`} />
                </label>
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
                      <thead className="bg-slate-50 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:bg-slate-900 dark:text-slate-400">
                        <tr>
                          <th className="px-4 py-3">User</th>
                          <th className="px-4 py-3">XP</th>
                          <th className="px-4 py-3">Role</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {users
                          .filter((u) =>
                            userSearch
                              ? `${u.full_name} ${u.email} ${u.username}`
                                  .toLowerCase()
                                  .includes(userSearch.toLowerCase())
                              : true
                          )
                          .map((u) => (
                            <tr key={u.id}>
                              <td className="px-4 py-3">
                                <p className="font-medium text-slate-900 dark:text-white">{u.full_name}</p>
                                <p className="text-[11px] text-slate-500 dark:text-slate-400">{u.email}</p>
                              </td>
                              <td className="px-4 py-3 font-semibold">{u.xp.toLocaleString()}</td>
                              <td className="px-4 py-3">
                                <select value={u.role}
                                  onChange={(event) => void handleRoleChange(u.id, event.target.value as UserRole)}
                                  className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
                                  <option value="student">student</option>
                                  <option value="mentor">mentor</option>
                                  <option value="admin">admin</option>
                                </select>
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>
            )}

            {tab === "problems" && (
              <section className="grid gap-6 lg:grid-cols-3">
                <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                  <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                    <Plus className="h-4 w-4 text-indigo-500" />New Problem
                  </h2>
                  {[
                    { label: "Slug", value: newProblemSlug, setter: setNewProblemSlug },
                    { label: "Title", value: newProblemTitle, setter: setNewProblemTitle },
                    { label: "Pattern", value: newProblemPattern, setter: setNewProblemPattern },
                    { label: "Topic", value: newProblemTopic, setter: setNewProblemTopic },
                  ].map(({ label, value, setter }) => (
                    <label key={label} className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                      {label}
                      <input value={value} onChange={(e) => setter(e.target.value)} className={inputClass} />
                    </label>
                  ))}
                  <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                    Description
                    <textarea value={newProblemDescription}
                      onChange={(e) => setNewProblemDescription(e.target.value)} rows={3}
                      className={inputClass} />
                  </label>
                  <button type="button" onClick={() => void handleCreateProblem()}
                    disabled={!newProblemSlug || !newProblemTitle || !newProblemDescription}
                    className="w-full rounded-lg bg-indigo-500 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
                    Create Problem
                  </button>
                </div>

                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none lg:col-span-2">
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
                      <thead className="bg-slate-50 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:bg-slate-900 dark:text-slate-400">
                        <tr>
                          <th className="px-4 py-3">Problem</th>
                          <th className="px-4 py-3">Pattern</th>
                          <th className="px-4 py-3">Published</th>
                          <th className="px-4 py-3 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {(problems?.items ?? []).map((p) => (
                          <tr key={p.id}>
                            <td className="px-4 py-3">
                              <p className="font-medium text-slate-900 dark:text-white">{p.title}</p>
                              <p className="text-[11px] text-slate-500 dark:text-slate-400">{p.slug}</p>
                            </td>
                            <td className="px-4 py-3 text-xs">{p.pattern_category}</td>
                            <td className="px-4 py-3">
                              <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${
                                p.difficulty === "hard"
                                  ? "bg-rose-500/15 text-rose-700 dark:text-rose-300"
                                  : p.difficulty === "medium"
                                    ? "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                                    : "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                              }`}>
                                {p.difficulty}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-right">
                              <button type="button" onClick={() => void handleDeleteProblem(p.id)}
                                aria-label="Delete problem"
                                className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-500">
                                <Trash2 className="h-4 w-4" />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>
            )}

            {tab === "achievements" && (
              <section className="max-w-xl space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                  <Plus className="h-4 w-4 text-indigo-500" />New Achievement
                </h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {[
                    { label: "Slug", value: newAchievementSlug, setter: setNewAchievementSlug },
                    { label: "Name", value: newAchievementName, setter: setNewAchievementName },
                    { label: "Category", value: newAchievementCategory, setter: setNewAchievementCategory },
                    { label: "Icon (emoji)", value: newAchievementIcon, setter: setNewAchievementIcon },
                  ].map(({ label, value, setter }) => (
                    <label key={label} className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                      {label}
                      <input value={value} onChange={(e) => setter(e.target.value)} className={inputClass} />
                    </label>
                  ))}
                </div>
                <label className="flex flex-col gap-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                  Description
                  <textarea value={newAchievementDescription}
                    onChange={(e) => setNewAchievementDescription(e.target.value)} rows={3}
                    className={inputClass} />
                </label>
                <button type="button" onClick={() => void handleCreateAchievement()}
                  disabled={!newAchievementSlug || !newAchievementName || !newAchievementDescription}
                  className="w-full rounded-lg bg-indigo-500 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
                  Create Achievement
                </button>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Editing existing achievements is available via the PATCH endpoint; the seed script remains the
                  canonical catalog source.
                </p>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}
