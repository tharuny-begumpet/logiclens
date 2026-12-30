import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  NotebookPen,
  LogOut,
  Moon,
  RefreshCw,
  Search,
  Sun,
  Trash2,
} from "lucide-react";
import { extractApiError } from "../api/client";
import { getProblems } from "../api/problems";
import {
  createJournalEntry,
  deleteJournalEntry,
  listJournalEntries,
} from "../api/journal";
import { AppNav } from "../components/AppNav";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { PATTERN_OPTIONS } from "../types/problems";
import type { PaginatedProblemsResponse, ProblemListItem } from "../types/problems";
import type { JournalListResponse } from "../types/reflections";

const inputClass =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200";

export function JournalPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [problems, setProblems] = useState<ProblemListItem[]>([]);
  const [problemId, setProblemId] = useState<number | null>(null);
  const [whatClicked, setWhatClicked] = useState("");
  const [mistakesMade, setMistakesMade] = useState("");
  const [keyTakeaway, setKeyTakeaway] = useState("");
  const [confidence, setConfidence] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);

  const [entries, setEntries] = useState<JournalListResponse | null>(null);
  const [search, setSearch] = useState("");
  const [patternFilter, setPatternFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadEntries = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const response = await listJournalEntries({
        search: search.trim() || undefined,
        pattern: patternFilter || undefined,
      });
      setEntries(response);
    } catch (err) {
      setError(extractApiError(err, "Failed to load journal entries."));
    } finally {
      setLoading(false);
    }
  }, [search, patternFilter]);

  const loadSolvedProblems = useCallback(async () => {
    try {
      const response: PaginatedProblemsResponse = await getProblems({
        status: "solved",
        page_size: 50,
      });
      setProblems(response.items);
      setProblemId((current) => current ?? response.items[0]?.id ?? null);
    } catch {
      setProblems([]);
    }
  }, []);

  useEffect(() => {
    void loadSolvedProblems();
  }, [loadSolvedProblems]);

  useEffect(() => {
    const timer = window.setTimeout(() => void loadEntries(), 300);
    return () => window.clearTimeout(timer);
  }, [loadEntries]);

  async function handleCreate() {
    if (!problemId || whatClicked.trim().length < 10) {
      setError("Pick a solved problem and write at least a couple of sentences.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      await createJournalEntry({
        problem_id: problemId,
        what_clicked: whatClicked,
        mistakes_made: mistakesMade || null,
        key_takeaway: keyTakeaway || null,
        confidence_rating: confidence,
      });
      setWhatClicked("");
      setMistakesMade("");
      setKeyTakeaway("");
      setConfidence(null);
      await loadEntries();
    } catch (err) {
      setError(extractApiError(err, "Failed to save the reflection."));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(entryId: number) {
    try {
      await deleteJournalEntry(entryId);
      await loadEntries();
    } catch (err) {
      setError(extractApiError(err, "Failed to delete the entry."));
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
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Logic Journal</h1>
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
              onClick={() => void loadEntries()}
              aria-label="Refresh journal"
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
          <p
            role="alert"
            className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            {error}
          </p>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
            <div className="flex items-center gap-2">
              <NotebookPen className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                New Reflection
              </h2>
            </div>

            <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Solved problem
              <select
                value={problemId ?? ""}
                onChange={(event) => setProblemId(Number(event.target.value))}
                className={inputClass}
              >
                <option value="">Select a solved problem</option>
                {problems.map((problem) => (
                  <option key={problem.id} value={problem.id}>
                    {problem.title}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              What clicked
              <textarea
                value={whatClicked}
                onChange={(event) => setWhatClicked(event.target.value)}
                rows={3}
                className={inputClass}
              />
            </label>

            <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Mistakes made
              <textarea
                value={mistakesMade}
                onChange={(event) => setMistakesMade(event.target.value)}
                rows={2}
                className={inputClass}
              />
            </label>

            <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Key takeaway
              <textarea
                value={keyTakeaway}
                onChange={(event) => setKeyTakeaway(event.target.value)}
                rows={2}
                className={inputClass}
              />
            </label>

            <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
              Confidence (1–5)
              <select
                value={confidence ?? ""}
                onChange={(event) =>
                  setConfidence(event.target.value ? Number(event.target.value) : null)
                }
                className={inputClass}
              >
                <option value="">Not set</option>
                {[1, 2, 3, 4, 5].map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>

            <button
              type="button"
              onClick={() => void handleCreate()}
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save reflection"}
            </button>
          </section>

          <section className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <label className="relative flex-1 min-w-[200px]">
                <span className="sr-only">Search journal</span>
                <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  type="search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search reflections"
                  className={`${inputClass} pl-9`}
                />
              </label>
              <select
                value={patternFilter}
                onChange={(event) => setPatternFilter(event.target.value)}
                className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="">All patterns</option>
                {PATTERN_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>

            {loading || entries === null ? (
              <div className="rounded-2xl border border-slate-200 bg-white px-6 py-12 text-center text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
                Loading entries...
              </div>
            ) : entries.items.length === 0 ? (
              <div className="rounded-2xl border border-slate-200 bg-white px-6 py-12 text-center text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
                No journal entries match yet. Solve a problem and save your first reflection.
              </div>
            ) : (
              <ul className="space-y-4">
                {entries.items.map((entry) => (
                  <li
                    key={entry.id}
                    className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold text-slate-900 dark:text-white">
                          {entry.problem_title ?? entry.title}
                        </p>
                        <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                          {entry.pattern_category ?? "Pattern"} ·{" "}
                          {entry.confidence_rating ? `confidence ${entry.confidence_rating}/5` : "no rating"}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => void handleDelete(entry.id)}
                        aria-label="Delete entry"
                        className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-500"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>

                    {entry.pattern_category && (
                      <ConceptVisualizer
                        hintText={`${entry.pattern_category} ${entry.problem_title ?? ""}`}
                        compact
                        label={`Pattern: ${entry.pattern_category}`}
                      />
                    )}

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60">
                        <p className="text-[10px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                          Your raw notes
                        </p>
                        <p className="mt-1.5 text-xs text-slate-700 dark:text-slate-200">
                          {entry.what_clicked}
                        </p>
                        {entry.mistakes_made && (
                          <p className="mt-2 text-xs text-rose-600/90 dark:text-rose-300/90">
                            Mistake: {entry.mistakes_made}
                          </p>
                        )}
                      </div>
                      <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-3">
                        <p className="text-[10px] font-semibold tracking-wide text-indigo-600 uppercase dark:text-indigo-300">
                          AI takeaway · {entry.ai_summary.source}
                        </p>
                        <p className="mt-1.5 text-xs text-slate-700 dark:text-slate-200">
                          <span className="font-semibold">Insight:</span> {entry.ai_summary.key_insight}
                        </p>
                        <p className="mt-1 text-xs text-slate-700 dark:text-slate-200">
                          <span className="font-semibold">Pitfall:</span> {entry.ai_summary.common_pitfall}
                        </p>
                        <p className="mt-1 text-xs text-slate-700 dark:text-slate-200">
                          <span className="font-semibold">Review tip:</span> {entry.ai_summary.review_tip}
                        </p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
