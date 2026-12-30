import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut, Moon, RefreshCw, Search, Sun, Users, X } from "lucide-react";
import { extractApiError } from "../api/client";
import { getStudentDetail, listStudents } from "../api/mentor";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type {
  StudentDetailResponse,
  StudentListResponse,
} from "../types/mentor";

export function MentorPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [data, setData] = useState<StudentListResponse | null>(null);
  const [detail, setDetail] = useState<StudentDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(searchInput), 350);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setData(await listStudents(search || undefined));
    } catch (err) {
      setError(extractApiError(err, "Failed to load the student roster."));
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void load();
  }, [load]);

  async function openDetail(studentId: number) {
    setError(null);
    try {
      setDetail(await getStudentDetail(studentId));
    } catch (err) {
      setError(extractApiError(err, "Failed to load the student snapshot."));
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
              LogicLens · Mentor Panel
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Student Roster</h1>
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

        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          <label className="relative flex-1">
            <span className="sr-only">Search students</span>
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Search by name, email, or username"
              className="w-full rounded-lg border border-slate-200 bg-white py-2 pr-3 pl-9 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            />
          </label>
        </div>

        {loading || data === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading students...
          </div>
        ) : data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
            <Users className="h-8 w-8 text-slate-400 dark:text-slate-500" />
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">No students found.</p>
          </div>
        ) : (
          <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
                <thead className="bg-slate-50 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:bg-slate-900 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Student</th>
                    <th className="px-4 py-3">XP</th>
                    <th className="px-4 py-3">Streak</th>
                    <th className="px-4 py-3">Solved</th>
                    <th className="px-4 py-3">Readiness</th>
                    <th className="px-4 py-3">Weak Patterns</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.items.map((student) => (
                    <tr
                      key={student.id}
                      onClick={() => void openDetail(student.id)}
                      className="cursor-pointer transition hover:bg-slate-50 dark:hover:bg-slate-900/60"
                    >
                      <td className="px-4 py-3">
                        <p className="font-medium text-slate-900 dark:text-white">{student.full_name}</p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">{student.email}</p>
                      </td>
                      <td className="px-4 py-3 font-semibold">{student.xp.toLocaleString()}</td>
                      <td className="px-4 py-3">{student.current_streak}</td>
                      <td className="px-4 py-3">{student.problems_solved}</td>
                      <td className="px-4 py-3">{student.interview_readiness.toFixed(1)}</td>
                      <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                        {student.weak_patterns.length > 0 ? student.weak_patterns.join(", ") : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </main>

      {detail && (
        <div role="dialog" aria-modal="true"
          className="fixed inset-0 z-50 flex justify-end bg-slate-950/50"
          onClick={() => setDetail(null)}>
          <div
            className="h-full w-full max-w-md overflow-y-auto border-l border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-900"
            onClick={(event) => event.stopPropagation()}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">{detail.summary.full_name}</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">{detail.summary.email}</p>
              </div>
              <button type="button" onClick={() => setDetail(null)} aria-label="Close"
                className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800">
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
              {[
                { label: "XP", value: detail.summary.xp.toLocaleString() },
                { label: "Streak", value: detail.summary.current_streak },
                { label: "Solved", value: detail.summary.problems_solved },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-xl border border-slate-200 p-2 dark:border-slate-700">
                  <p className="text-[10px] font-semibold text-slate-500 uppercase dark:text-slate-400">{label}</p>
                  <p className="text-sm font-bold text-indigo-600 dark:text-indigo-300">{value}</p>
                </div>
              ))}
            </div>

            <section className="mt-5">
              <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Logic DNA</h3>
              <ul className="mt-2 space-y-2">
                {detail.logic_dna_traits.map((trait) => (
                  <li key={trait.key}>
                    <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                      <span>{trait.label}</span>
                      <span className="font-semibold">{trait.score.toFixed(1)}</span>
                    </div>
                    <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                      <div className="h-full rounded-full bg-indigo-500" style={{ width: `${trait.score}%` }} />
                    </div>
                  </li>
                ))}
              </ul>
            </section>

            <section className="mt-5">
              <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Weak Patterns</h3>
              <p className="mt-1 text-sm text-slate-700 dark:text-slate-200">
                {detail.summary.weak_patterns.length > 0 ? detail.summary.weak_patterns.join(", ") : "None recorded"}
              </p>
            </section>

            <section className="mt-5">
              <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Recent Replays</h3>
              <ul className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-200">
                {detail.recent_replays.length === 0 && <li>—</li>}
                {detail.recent_replays.map((replay) => (
                  <li key={replay.id} className="rounded-lg border border-slate-200 px-3 py-1.5 dark:border-slate-700">
                    {replay.problem_title} · {replay.pattern ?? "pattern n/a"} · {replay.hints_used} hints · {replay.status}
                  </li>
                ))}
              </ul>
            </section>

            <section className="mt-5">
              <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Recent Journals</h3>
              <ul className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-200">
                {detail.recent_journals.length === 0 && <li>—</li>}
                {detail.recent_journals.map((journal) => (
                  <li key={journal.id} className="rounded-lg border border-slate-200 px-3 py-1.5 dark:border-slate-700">
                    {journal.title}
                    {journal.confidence_rating ? ` · confidence ${journal.confidence_rating}/5` : ""}
                  </li>
                ))}
              </ul>
            </section>

            <section className="mt-5">
              <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">Mock Interviews</h3>
              <ul className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-200">
                {detail.recent_interviews.length === 0 && <li>—</li>}
                {detail.recent_interviews.map((interview) => (
                  <li key={interview.id} className="rounded-lg border border-slate-200 px-3 py-1.5 dark:border-slate-700">
                    {interview.problem_title} · {interview.persona} ·{" "}
                    {interview.overall_score !== null ? `${interview.overall_score.toFixed(1)}/100` : interview.status}
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
