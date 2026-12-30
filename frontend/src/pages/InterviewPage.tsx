import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Clock,
  LogOut,
  MessageSquare,
  Moon,
  RefreshCw,
  Send,
  Sparkles,
  Sun,
} from "lucide-react";
import { extractApiError } from "../api/client";
import {
  finishInterview,
  getInterview,
  listInterviews,
  sendInterviewTurn,
  startInterview,
} from "../api/interviews";
import { getProblems } from "../api/problems";
import { AppNav } from "../components/AppNav";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import {
  INTERVIEW_DIFFICULTY_OPTIONS,
  INTERVIEW_PERSONA_OPTIONS,
  SCORECARD_DIMENSIONS,
  type InterviewDetailResponse,
  type InterviewDifficultyValue,
  type InterviewListResponse,
  type InterviewPersonaValue,
} from "../types/interview";
import type { ProblemListItem } from "../types/problems";

const STATUS_STYLES: Record<string, string> = {
  completed: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  in_progress: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  abandoned: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

function formatElapsed(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function InterviewPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [problems, setProblems] = useState<ProblemListItem[]>([]);
  const [selectedProblemId, setSelectedProblemId] = useState<number | "">("");
  const [selectedDifficulty, setSelectedDifficulty] = useState<InterviewDifficultyValue | "">("");
  const [selectedPersona, setSelectedPersona] = useState<InterviewPersonaValue>("interviewer");
  const [starting, setStarting] = useState(false);

  const [sessions, setSessions] = useState<InterviewListResponse | null>(null);
  const [listLoading, setListLoading] = useState(true);

  const [activeSession, setActiveSession] = useState<InterviewDetailResponse | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [response, setResponse] = useState("");
  const [sending, setSending] = useState(false);
  const [finishing, setFinishing] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const transcriptRef = useRef<HTMLDivElement>(null);
  const timerRef = useRef<number | null>(null);

  const loadSessions = useCallback(async () => {
    setListLoading(true);
    try {
      setSessions(await listInterviews());
    } finally {
      setListLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
    getProblems({ page_size: 50 })
      .then((r) => setProblems(r.items))
      .catch(() => setProblems([]));
  }, [loadSessions]);

  useEffect(() => {
    if (activeSession?.summary.status === "in_progress") {
      timerRef.current = window.setInterval(
        () => setElapsed((s) => s + 1),
        1000
      );
    }
    return () => {
      if (timerRef.current !== null) window.clearInterval(timerRef.current);
    };
  }, [activeSession?.summary.status]);

  useEffect(() => {
    if (transcriptRef.current) {
      transcriptRef.current.scrollTop = transcriptRef.current.scrollHeight;
    }
  }, [activeSession?.transcript.length]);

  async function handleStart() {
    setError(null);
    setStarting(true);
    try {
      const session = await startInterview({
        problem_id: selectedProblemId !== "" ? selectedProblemId : null,
        difficulty: selectedDifficulty !== "" ? selectedDifficulty : null,
        persona: selectedPersona,
      });
      setActiveSession(session);
      setElapsed(0);
      await loadSessions();
    } catch (err) {
      setError(extractApiError(err, "Failed to start interview."));
    } finally {
      setStarting(false);
    }
  }

  async function handleTurn() {
    if (!activeSession || !response.trim()) return;
    setSending(true);
    setError(null);
    try {
      const result = await sendInterviewTurn(activeSession.summary.id, response.trim());
      setActiveSession((current) =>
        current ? { ...current, transcript: result.transcript } : current
      );
      setResponse("");
    } catch (err) {
      setError(extractApiError(err, "Failed to send response."));
    } finally {
      setSending(false);
    }
  }

  async function handleFinish() {
    if (!activeSession) return;
    setFinishing(true);
    setError(null);
    try {
      const result = await finishInterview(activeSession.summary.id);
      setActiveSession(result);
      if (timerRef.current !== null) window.clearInterval(timerRef.current);
      await loadSessions();
    } catch (err) {
      setError(extractApiError(err, "Failed to evaluate the interview."));
    } finally {
      setFinishing(false);
    }
  }

  async function handleViewSession(sessionId: number) {
    try {
      setActiveSession(await getInterview(sessionId));
    } catch (err) {
      setError(extractApiError(err, "Failed to load session."));
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const selectClass =
    "rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:text-sm";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              LogicLens · Think Before You Code
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">AI Mock Interview</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle color theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void loadSessions()} aria-label="Refresh"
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

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        {!activeSession ? (
          <div className="grid gap-6 lg:grid-cols-3">
            <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">New Interview</h2>
              <div className="space-y-3">
                <label className="flex flex-col gap-1 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                  Problem
                  <select value={selectedProblemId} onChange={(e) => setSelectedProblemId(e.target.value ? Number(e.target.value) : "")} className={selectClass}>
                    <option value="">Auto-pick (weak pattern first)</option>
                    {problems.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                  Difficulty filter
                  <select value={selectedDifficulty} onChange={(e) => setSelectedDifficulty(e.target.value as InterviewDifficultyValue | "")} className={selectClass}>
                    <option value="">Any</option>
                    {INTERVIEW_DIFFICULTY_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
                  Persona
                  <select value={selectedPersona} onChange={(e) => setSelectedPersona(e.target.value as InterviewPersonaValue)} className={selectClass}>
                    {INTERVIEW_PERSONA_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </label>
              </div>
              <button type="button" onClick={() => void handleStart()} disabled={starting}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
                <MessageSquare className="h-4 w-4" />
                {starting ? "Starting..." : "Start Mock Interview"}
              </button>
            </section>

            <section className="space-y-3 lg:col-span-2">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Past Sessions</h2>
              {listLoading ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">Loading...</p>
              ) : !sessions?.has_data ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">No mock interviews yet.</p>
              ) : (
                sessions.items.map((item) => (
                  <button key={item.id} type="button" onClick={() => void handleViewSession(item.id)}
                    className="w-full rounded-2xl border border-slate-200 bg-white p-4 text-left transition hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900/80 dark:hover:bg-slate-900">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-slate-900 dark:text-white">{item.problem_title}</p>
                      <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${STATUS_STYLES[item.status] ?? STATUS_STYLES.in_progress}`}>{item.status.replace("_", " ")}</span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                      {item.problem_pattern} · {item.problem_difficulty} · {item.persona.replace("_", " ")} · {item.turns} turns
                      {item.overall_score !== null ? ` · ${item.overall_score.toFixed(1)}/100` : ""}
                    </p>
                  </button>
                ))
              )}
            </section>
          </div>
        ) : activeSession.summary.status !== "in_progress" ? (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
              <div>
                <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                  Interview Complete — {activeSession.summary.problem_title}
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {activeSession.summary.persona.replace("_", " ")} · {activeSession.summary.problem_difficulty} · {activeSession.summary.turns} turns
                </p>
              </div>
              <button type="button" onClick={() => setActiveSession(null)}
                className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
                New Interview
              </button>
            </div>

            {activeSession.scorecard && (
              <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">Scorecard</h3>
                  <span className="text-2xl font-bold text-indigo-600 dark:text-indigo-300">
                    {activeSession.scorecard.overall.toFixed(1)}/100
                  </span>
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  {SCORECARD_DIMENSIONS.map((dim) => (
                    <div key={dim.key}>
                      <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                        <span>{dim.label}</span>
                        <span className="font-semibold">
                          {(activeSession.scorecard![dim.key as keyof typeof activeSession.scorecard] as number).toFixed(1)}
                        </span>
                      </div>
                      <div className="mt-1 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                        <div className="h-full rounded-full bg-indigo-500"
                          style={{ width: `${activeSession.scorecard![dim.key as keyof typeof activeSession.scorecard]}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
                {activeSession.scorecard.strengths.length > 0 && (
                  <div className="mt-4">
                    <p className="text-xs font-semibold tracking-wide text-emerald-600 uppercase dark:text-emerald-300">Strengths</p>
                    <ul className="mt-1 list-inside list-disc text-sm text-slate-700 dark:text-slate-200">
                      {activeSession.scorecard.strengths.map((s) => <li key={s}>{s}</li>)}
                    </ul>
                  </div>
                )}
                {activeSession.scorecard.improvements.length > 0 && (
                  <div className="mt-3">
                    <p className="text-xs font-semibold tracking-wide text-amber-600 uppercase dark:text-amber-300">Focus Areas</p>
                    <ul className="mt-1 list-inside list-disc text-sm text-slate-700 dark:text-slate-200">
                      {activeSession.scorecard.improvements.map((s) => <li key={s}>{s}</li>)}
                    </ul>
                  </div>
                )}
                {activeSession.feedback_summary && (
                  <p className="mt-3 text-sm text-slate-700 dark:text-slate-200">{activeSession.feedback_summary}</p>
                )}
                <div className="mt-4 flex flex-wrap gap-2">
                  <Link to="/revision" className="rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400">
                    Go to Revision
                  </Link>
                  <Link to="/problems" className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
                    Problem Library
                  </Link>
                </div>
              </article>
            )}
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">{activeSession.summary.problem_title}</p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    {activeSession.summary.problem_pattern} · {activeSession.summary.problem_difficulty} · {activeSession.summary.persona.replace("_", " ")}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-1.5 rounded-full bg-amber-500/10 px-3 py-1 text-xs font-semibold text-amber-700 dark:text-amber-300">
                    <Clock className="h-3.5 w-3.5" />{formatElapsed(elapsed)}
                  </span>
                  <button type="button" onClick={() => void handleFinish()} disabled={finishing}
                    className="rounded-lg bg-rose-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-rose-400 disabled:opacity-50">
                    {finishing ? "Evaluating..." : "End & Evaluate"}
                  </button>
                </div>
              </div>

              <div ref={transcriptRef}
                className="max-h-[420px] space-y-3 overflow-y-auto rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                {activeSession.transcript.map((msg, index) => (
                  <div key={index} className={`flex ${msg.role === "student" ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[80%] rounded-xl px-4 py-2.5 text-sm ${
                      msg.role === "interviewer"
                        ? "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100"
                        : "bg-indigo-500 text-white"
                    }`}>
                      <p className="text-[10px] font-semibold mb-1 opacity-70 capitalize">{msg.role}</p>
                      {msg.text}
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex gap-2">
                <textarea value={response}
                  onChange={(e) => setResponse(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void handleTurn(); } }}
                  rows={3}
                  placeholder="Type your response (Enter to send, Shift+Enter for new line)..."
                  className="flex-1 rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200" />
                <button type="button" onClick={() => void handleTurn()} disabled={sending || !response.trim()}
                  aria-label="Send response"
                  className="inline-flex w-12 items-center justify-center rounded-xl bg-indigo-500 text-white transition hover:bg-indigo-400 disabled:opacity-50">
                  <Send className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="space-y-4">
              <ConceptVisualizer
                hintText={`${activeSession.summary.problem_pattern} ${activeSession.summary.problem_title}`}
                compact
                label="Interactive Pattern Visual"
              />
              <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                  <Sparkles className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
                  Interview Tips
                </div>
                <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                  {[
                    "Name the pattern before describing the solution.",
                    "State the edge cases explicitly (empty input, single element).",
                    "Declare time and space complexity as you go.",
                    "Explain the invariant that makes your approach correct.",
                    "Walk through one concrete example with the smallest non-trivial input.",
                  ].map((tip) => (
                    <li key={tip} className="flex items-start gap-1.5">
                      <span className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500">→</span>
                      {tip}
                    </li>
                  ))}
                </ul>
              </section>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
