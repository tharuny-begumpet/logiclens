import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Lightbulb, LogOut, Moon, RefreshCw, Sun, User as UserIcon } from "lucide-react";
import { extractApiError } from "../api/client";
import { getWorkspaceSession, requestWorkspaceHint, updateWorkspacePersona } from "../api/workspace";
import { AppNav } from "../components/AppNav";
import { CoachPanel } from "../components/workspace/CoachPanel";
import { ExplainGate } from "../components/workspace/ExplainGate";
import { Stage1Panel } from "../components/workspace/Stage1Panel";
import { Stage2Panel } from "../components/workspace/Stage2Panel";
import { Stage3Panel } from "../components/workspace/Stage3Panel";
import { UnderstandPanel } from "../components/workspace/UnderstandPanel";
import { WorkspaceStepper } from "../components/workspace/WorkspaceStepper";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { WorkspacePersonaValue, WorkspaceSessionResponse } from "../types/workspace";
import { WORKSPACE_PERSONA_OPTIONS } from "../types/workspace";

const DIFFICULTY_BADGES: Record<string, string> = {
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

export function WorkspacePage() {
  const { id } = useParams<{ id: string }>();
  const problemId = Number(id);
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [session, setSession] = useState<WorkspaceSessionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [hintClue, setHintClue] = useState<string | null>(null);

  const loadSession = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setSession(await getWorkspaceSession(problemId));
    } catch (err) {
      setError(extractApiError(err, "Failed to load the workspace session."));
    } finally {
      setLoading(false);
    }
  }, [problemId]);

  useEffect(() => {
    if (Number.isFinite(problemId) && problemId > 0) {
      void loadSession();
    } else {
      setError("Invalid workspace problem id.");
      setLoading(false);
    }
  }, [loadSession, problemId]);

  async function handleHint() {
    if (!session) return;
    setError(null);
    try {
      const hint = await requestWorkspaceHint(session.problem.id, session.current_stage);
      setHintClue(`Hint (level ${hint.level}/3): ${hint.clue}`);
    } catch (err) {
      setError(extractApiError(err, "Failed to get a hint."));
    }
  }

  async function handlePersonaChange(persona: WorkspacePersonaValue) {
    try {
      setSession(await updateWorkspacePersona(problemId, persona));
    } catch (err) {
      setError(extractApiError(err, "Failed to switch persona."));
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
          <div className="flex items-center gap-3">
            <Link
              to="/problems"
              aria-label="Back to problem library"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div>
              <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
                LogicLens · Think Before You Code
              </p>
              <h1 className="text-lg font-bold tracking-tight sm:text-xl">
                {session ? session.problem.title : "3-Stage Workspace"}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <label className="flex items-center gap-2 text-xs font-semibold text-slate-600 dark:text-slate-300">
              Persona
              <select
                value={session?.persona ?? "socratic"}
                onChange={(event) =>
                  void handlePersonaChange(event.target.value as WorkspacePersonaValue)
                }
                disabled={!session}
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                {WORKSPACE_PERSONA_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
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
              onClick={() => void loadSession()}
              aria-label="Refresh workspace"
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

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void loadSession()}
              className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-semibold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {hintClue && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-800 dark:text-amber-200">
            {hintClue}
          </div>
        )}

        {loading || session === null ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-16 text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400 dark:shadow-none">
            Loading workspace...
          </div>
        ) : (
          <>
            <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${
                      DIFFICULTY_BADGES[session.problem.difficulty] ?? DIFFICULTY_BADGES.medium
                    }`}
                  >
                    {session.problem.difficulty}
                  </span>
                  <span className="rounded-full bg-indigo-500/10 px-2.5 py-1 text-xs font-medium text-indigo-700 dark:text-indigo-300">
                    {session.problem.pattern_category}
                  </span>
                  <span className="rounded-full bg-slate-500/10 px-2.5 py-1 text-xs font-medium text-slate-600 dark:text-slate-300">
                    {session.problem.topic}
                  </span>
                </div>
                <p className="max-w-2xl text-sm text-slate-600 dark:text-slate-300">
                  {session.problem.description}
                </p>
              </div>
              <WorkspaceStepper session={session} />
            </section>

            <div className="grid gap-6 lg:grid-cols-3">
              <div className="space-y-6 lg:col-span-2">
                {/* Pre-coding interactive visualization automatically shown before editor unlocks */}
                <ConceptVisualizer
                  hintText={`${session.problem.pattern_category} ${session.problem.topic} ${session.problem.title} ${session.problem.description}`}
                  compact={session.stage3_unlocked}
                  label={
                    session.stage3_unlocked
                      ? "Pattern Visualization (Reference)"
                      : "Understand Visually Before Coding"
                  }
                />
                {!session.understand_passed ? (
                  <UnderstandPanel session={session} onSessionChanged={() => void loadSession()} />
                ) : !session.explain_unlocked ? (
                  <Stage1Panel session={session} onSessionChanged={() => void loadSession()} />
                ) : !session.stage2_unlocked ? (
                  <ExplainGate session={session} onSessionChanged={() => void loadSession()} />
                ) : !session.stage3_unlocked ? (
                  <Stage2Panel session={session} onSessionChanged={() => void loadSession()} />
                ) : (
                  <Stage3Panel session={session} onSessionChanged={() => void loadSession()} />
                )}
              </div>

              <div className="space-y-6">
                <button
                  type="button"
                  onClick={() => void handleHint()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs font-semibold text-amber-700 transition hover:bg-amber-500/20 dark:text-amber-300"
                >
                  <Lightbulb className="h-4 w-4" />
                  Need a Hint?
                </button>
                <CoachPanel session={session} />
                <section className="rounded-2xl border border-slate-200 bg-white p-5 text-xs text-slate-600 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 dark:shadow-none">
                  <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                    Session Snapshot
                  </h2>
                  <ul className="mt-3 space-y-1.5">
                    <li>Stage: {session.current_stage} of 3</li>
                    <li>Language: {session.language}</li>
                    <li>Hints used: {session.hints_used}</li>
                    <li>Status: {session.status.replace("_", " ")}</li>
                    {session.pattern_choice && <li>Pattern: {session.pattern_choice}</li>}
                    {session.time_complexity && <li>Declared time: {session.time_complexity}</li>}
                  </ul>
                </section>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
