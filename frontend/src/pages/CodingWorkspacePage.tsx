/**
 * CodingWorkspacePage — full-screen VS Code-style IDE
 *
 * Bug fixes applied in this version:
 * 1. Run/Submit no longer blocked by stage gates (removed from workspace_service)
 * 2. Stale state cleared before every new execution (setRunResult(null) etc.)
 * 3. Pyodide tracer uses a fixed injection pattern (runPyodideTrace)
 * 4. handleVisualize always clears traceLoading in finally
 * 5. code ref used in keyboard shortcut handlers to avoid stale closures
 * 6. Monaco editor onChange always updates both state and localStorage
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Editor from "@monaco-editor/react";
import {
  BookMarked,
  Bug,
  ChevronDown,
  Copy,
  Download,
  Eye,
  Lightbulb,
  LogOut,
  Moon,
  Play,
  RotateCcw,
  Save,
  Send,
  Settings,
  Sparkles,
  Sun,
  Upload,
  X,
} from "lucide-react";
import { extractApiError } from "../api/client";
import {
  backendVisualize,
  debugAnalyze,
  deleteCodeLibraryItem,
  fetchCodingMentor,
  listCodeLibrary,
  saveCodeLibraryItem,
} from "../api/coding";
import {
  getWorkspaceSession,
  requestWorkspaceHint,
  runWorkspaceCode,
  submitWorkspaceCode,
} from "../api/workspace";
import { listReplays } from "../api/replays";
import { AppNav } from "../components/AppNav";
import { AnalysisPanel } from "../components/coding/AnalysisPanel";
import { AttemptsHistory, saveAttempt } from "../components/coding/AttemptsHistory";
import type { AttemptRecord } from "../components/coding/AttemptsHistory";
import { ExecutionConsole } from "../components/coding/ExecutionConsole";
import type { DebugErrorInfo } from "../components/coding/ExecutionConsole";
import { ExecutionVisualizer } from "../components/coding/ExecutionVisualizer";
import { MentorPanel } from "../components/coding/MentorPanel";
import { RevealSolution } from "../components/coding/RevealSolution";
import { SplitPane } from "../components/coding/SplitPane";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { WS_KEYS, readLS, writeLS } from "../hooks/useWorkspacePersistence";
import {
  CODING_LANGUAGE_OPTIONS,
  type CodingLanguageValue,
  type CodeItemResponse,
  type DebugAnalyzeResponse,
  type DebugVisualizeResponse,
  type MentorResponse,
} from "../types/coding";
import type { ReplayListResponse } from "../types/reflections";
import type {
  ExecutionResultResponse,
  SubmitResultResponse,
  WorkspaceSessionResponse,
} from "../types/workspace";
import { runPyodideTrace } from "../utils/pyodideTrace";

const MONACO_LANG: Record<string, string> = {
  python: "python",
  java: "java",
  c: "c",
  cpp: "cpp",
  javascript: "javascript",
};

type RightTab = "console" | "visualizer" | "analysis" | "mentor" | "attempts";
type SideTab = "problems" | "custom" | "debug" | "history" | "bookmarks" | "solutions";

export function CodingWorkspacePage() {
  const { id } = useParams<{ id: string }>();
  const problemId = Number(id);
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  /* ─── Session ─────────────────────────────────────────────────────────── */
  const [session, setSession] = useState<WorkspaceSessionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  /* ─── Editor state (all persisted to localStorage) ─────────────────────── */
  const [language, setLanguage] = useState<CodingLanguageValue>(
    () => readLS<CodingLanguageValue>(WS_KEYS.lang(problemId), "python"),
  );
  const [code, setCode] = useState<string>(
    () => readLS<string>(WS_KEYS.code(problemId), ""),
  );
  // Keep refs so keyboard-shortcut closures always read the latest state
  const codeRef = useRef<string>(code);
  const languageRef = useRef<CodingLanguageValue>(language);
  const stdinRef = useRef<string>("");
  const busyRef = useRef<string | null>(null);
  const editorRef = useRef<unknown | null>(null);
  const autoSaveTimer = useRef<number | null>(null);

  /* ─── User stdin state (auto-shown when input() detected) ───────────────── */
  const [userStdin, setUserStdin] = useState<string>(
    () => readLS<string>(`logiclens.ws.stdin.${problemId}`, ""),
  );
  const [showStdinPanel, setShowStdinPanel] = useState<boolean>(false);
  const needsInput = /\binput\s*\(/.test(code);

  /* ─── Editor settings (persisted) ──────────────────────────────────────── */
  const [fontSize, setFontSize] = useState(() => readLS<number>(WS_KEYS.fontSize, 14));
  const [wordWrap, setWordWrap] = useState(() => readLS<boolean>(WS_KEYS.wordWrap, false));
  const [minimap, setMinimap] = useState(() => readLS<boolean>(WS_KEYS.minimap, false));
  const [showSettings, setShowSettings] = useState(false);

  /* ─── Panel state (persisted) ───────────────────────────────────────────── */
  const [rightTab, setRightTab] = useState<RightTab>(
    () => readLS<RightTab>(WS_KEYS.rightTab, "console"),
  );
  const [sideTab, setSideTab] = useState<SideTab>(
    () => readLS<SideTab>(WS_KEYS.sideTab, "problems"),
  );
  const [sideOpen, setSideOpen] = useState(() => readLS<boolean>("logiclens.ws.sideOpen", true));

  /* ─── Results ───────────────────────────────────────────────────────────── */
  const [runResult, setRunResult] = useState<ExecutionResultResponse | null>(null);
  const [submitResult, setSubmitResult] = useState<SubmitResultResponse | null>(null);
  const [debugError, setDebugError] = useState<DebugErrorInfo | null>(null);
  const [trace, setTrace] = useState<DebugVisualizeResponse | null>(null);
  const [traceLoading, setTraceLoading] = useState(false);
  const [liveVizEnabled, setLiveVizEnabled] = useState<boolean>(
    () => readLS<boolean>("logiclens.ws.liveViz", true),
  );
  const [analysis, setAnalysis] = useState<DebugAnalyzeResponse | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [mentor, setMentor] = useState<MentorResponse | null>(null);
  const [mentorLoading, setMentorLoading] = useState(false);
  const [replays, setReplays] = useState<ReplayListResponse | null>(null);
  const [library, setLibrary] = useState<CodeItemResponse[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [hintClue, setHintClue] = useState<{ text: string; level: number } | null>(null);
  const [consoleHeight, setConsoleHeight] = useState<number>(() =>
    readLS<number>("logiclens.ws.consoleHeight", 320),
  );
  const resizingConsoleRef = useRef(false);

  /* ─── Keep refs in sync with state ─────────────────────────────────────── */
  useEffect(() => {
    codeRef.current = code;
  }, [code]);
  useEffect(() => {
    languageRef.current = language;
  }, [language]);
  useEffect(() => {
    stdinRef.current = userStdin;
    writeLS(`logiclens.ws.stdin.${problemId}`, userStdin);
  }, [userStdin, problemId]);
  useEffect(() => {
    busyRef.current = busy;
  }, [busy]);
  useEffect(() => {
    if (needsInput) setShowStdinPanel(true);
  }, [needsInput]);
  useEffect(() => {
    writeLS("logiclens.ws.consoleHeight", consoleHeight);
  }, [consoleHeight]);
  useEffect(() => {
    writeLS("logiclens.ws.liveViz", liveVizEnabled);
  }, [liveVizEnabled]);
  // Debounced live visualization preview updates as the user types code
  const [liveCodeSample, setLiveCodeSample] = useState<string>(code);
  useEffect(() => {
    if (!liveVizEnabled) return;
    const t = window.setTimeout(() => setLiveCodeSample(code), 450);
    return () => window.clearTimeout(t);
  }, [code, liveVizEnabled]);
  useEffect(() => {
    function onMove(e: MouseEvent) {
      if (!resizingConsoleRef.current) return;
      const next = Math.max(180, Math.min(window.innerHeight - 220, window.innerHeight - e.clientY - 56));
      setConsoleHeight(next);
    }
    function onUp() {
      resizingConsoleRef.current = false;
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, []);

  /* ─── Persist settings ──────────────────────────────────────────────────── */
  useEffect(() => { writeLS(WS_KEYS.rightTab, rightTab); }, [rightTab]);
  useEffect(() => { writeLS(WS_KEYS.sideTab, sideTab); }, [sideTab]);
  useEffect(() => { writeLS("logiclens.ws.sideOpen", sideOpen); }, [sideOpen]);
  useEffect(() => { writeLS(WS_KEYS.fontSize, fontSize); }, [fontSize]);
  useEffect(() => { writeLS(WS_KEYS.wordWrap, wordWrap); }, [wordWrap]);
  useEffect(() => { writeLS(WS_KEYS.minimap, minimap); }, [minimap]);
  useEffect(() => {
    if (problemId > 0) writeLS(WS_KEYS.lastProblemId, problemId);
  }, [problemId]);

  /* ─── Auto-save drafts (debounced 800 ms) ──────────────────────────────── */
  useEffect(() => {
    if (!problemId) return;
    if (autoSaveTimer.current !== null) window.clearTimeout(autoSaveTimer.current);
    autoSaveTimer.current = window.setTimeout(() => {
      writeLS(WS_KEYS.code(problemId), codeRef.current);
      writeLS(WS_KEYS.lang(problemId), languageRef.current);
    }, 800);
    return () => {
      if (autoSaveTimer.current !== null) window.clearTimeout(autoSaveTimer.current);
    };
  }, [code, language, problemId]);

  /* ─── Load session ──────────────────────────────────────────────────────── */
  const refreshSession = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const loaded = await getWorkspaceSession(problemId);
      setSession(loaded);
      const savedLang = readLS<string>(WS_KEYS.lang(problemId), "");
      const resolvedLang = (savedLang || loaded.problem.languages[0] || "python") as CodingLanguageValue;
      setLanguage(resolvedLang);
      languageRef.current = resolvedLang;
      const savedCode = readLS<string>(WS_KEYS.code(problemId), "");
      const resolvedCode =
        savedCode ||
        loaded.last_code ||
        loaded.problem.starter_template ||
        "# Write your solution here\n";
      setCode(resolvedCode);
      codeRef.current = resolvedCode;
    } catch (err) {
      setError(extractApiError(err, "Failed to load the workspace session."));
    } finally {
      setLoading(false);
    }
  }, [problemId]);

  useEffect(() => {
    if (Number.isFinite(problemId) && problemId > 0) void refreshSession();
  }, [refreshSession, problemId]);

  useEffect(() => {
    void listReplays().then(setReplays).catch(() => setReplays(null));
    void listCodeLibrary().then((r) => setLibrary(r.items)).catch(() => setLibrary([]));
  }, []);

  /* ─── Keyboard shortcuts (using refs to avoid stale closures) ───────────── */
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const ctrl = e.ctrlKey || e.metaKey;
      if (ctrl && !e.shiftKey && e.key === "s") {
        e.preventDefault();
        writeLS(WS_KEYS.code(problemId), codeRef.current);
        writeLS(WS_KEYS.lang(problemId), languageRef.current);
        setSavedMsg("Draft saved ✓");
        window.setTimeout(() => setSavedMsg(null), 1800);
      }
      if (ctrl && !e.shiftKey && e.key === "Enter") {
        e.preventDefault();
        if (busyRef.current === null) {
          void doRun(codeRef.current, languageRef.current);
        }
      }
      if (ctrl && e.shiftKey && e.key === "Enter") {
        e.preventDefault();
        if (busyRef.current === null) {
          void doSubmit(codeRef.current, languageRef.current);
        }
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [problemId]);

  /* ─── Core execution functions (use current code/language from refs) ─────── */
  async function guard<T>(label: string, action: () => Promise<T>): Promise<T | null> {
    setError(null);
    setBusy(label);
    try {
      return await action();
    } catch (err) {
      setError(extractApiError(err, `${label} failed.`));
      return null;
    } finally {
      setBusy(null);
    }
  }

  /**
   * Immediately wipe all stale execution, trace, and analysis state before a new run.
   */
  function resetExecutionOutputs() {
    setRunResult(null);
    setSubmitResult(null);
    setDebugError(null);
    setTrace(null);
    setAnalysis(null);
  }

  /**
   * doRun: execute current code with optional stdin AND generate a fresh trace.
   */
  async function doRun(currentCode: string, currentLanguage: CodingLanguageValue) {
    resetExecutionOutputs();
    setRightTab("console");
    const activeStdin = stdinRef.current;

    // Trigger fresh visualization alongside execution without stale reuse
    void handleVisualize(false);

    const result = await guard(
      "Run",
      () =>
        runWorkspaceCode(problemId, {
          language: currentLanguage,
          code: currentCode,
          stdin:
            activeStdin.length > 0 || /\binput\s*\(/.test(currentCode)
              ? activeStdin
              : null,
        }),
    );
    if (result) {
      setRunResult(result);
      if (result.status !== "accepted" && result.stderr) {
        setDebugError(buildDebugError(result.stderr, result.status));
      }
    }
  }

  async function handleRun() {
    return doRun(codeRef.current, languageRef.current);
  }

  /**
   * doSubmit: submit the current code and display full result with feedback.
   * Always clears stale state (output, trace, analysis) first.
   */
  async function doSubmit(currentCode: string, currentLanguage: CodingLanguageValue) {
    resetExecutionOutputs();
    setRightTab("console");

    // Generate a fresh trace on submit as well
    void handleVisualize(false);

    const result = await guard(
      "Submit",
      () => submitWorkspaceCode(problemId, { language: currentLanguage, code: currentCode }),
    );
    if (result) {
      setSubmitResult(result);
      setRunResult(result.execution);
      await refreshSession();
      saveAttempt(problemId, {
        timestamp: Date.now(),
        code: currentCode,
        language: currentLanguage,
        status: result.evaluation_status as AttemptRecord["status"],
        passed: result.execution.passed,
        total: result.execution.total,
        verdictSummary: result.verdict_summary,
      });
      if (result.execution.status !== "accepted" && result.execution.stderr) {
        setDebugError(buildDebugError(result.execution.stderr, result.execution.status));
      }
    }
  }

  async function handleSubmit() {
    return doSubmit(codeRef.current, languageRef.current);
  }

  /**
   * handleAnalyze: clears stale analysis immediately and fetches fresh diagnostics.
   */
  async function handleAnalyze() {
    setAnalysis(null);
    setAnalysisLoading(true);
    setRightTab("analysis");
    try {
      const result = await guard("Analyze", () =>
        debugAnalyze({
          code: codeRef.current,
          language: languageRef.current,
          problem_statement: session?.problem.description ?? null,
          sample_input: stdinRef.current || null,
          expected_output: session?.problem.test_cases?.[0]?.expected_output ?? null,
        }),
      );
      if (result) setAnalysis(result);
    } finally {
      setAnalysisLoading(false);
    }
  }

  async function handleHint() {
    setHintClue(null);
    const result = await guard("Hint", () =>
      requestWorkspaceHint(problemId, session?.current_stage ?? 1),
    );
    if (result) {
      setHintClue({ text: result.clue, level: result.level });
      setRightTab("console");
    }
  }

  /**
   * handleVisualize: always clears stale trace and captures fresh execution steps.
   * For Python, uses Pyodide with stdin simulation. Always resets traceLoading in finally.
   */
  async function handleVisualize(switchTab = true) {
    setTrace(null);
    setTraceLoading(true);
    if (switchTab) setRightTab("visualizer");

    try {
      const currentCode = codeRef.current;
      const currentLanguage = languageRef.current;

      if (currentLanguage === "python") {
        const pyResult = await runPyodideTrace(currentCode, stdinRef.current);
        setTrace(pyResult);
      } else {
        const serverResult = await backendVisualize({
          code: currentCode,
          language: currentLanguage,
          sample_input: stdinRef.current || null,
        });
        setTrace(serverResult);
      }
    } catch (err) {
      const msg = extractApiError(err, "Visualization failed.");
      setError(msg);
      setTrace({
        engine: "simulated",
        language: languageRef.current,
        steps: [],
        stdout: "",
        stderr: msg,
        status: "runtime_error",
        error: {
          type: "VisualizerError",
          line: null,
          message: msg,
          expected: null,
          actual: null,
          hint: "Try running Visualization again or check for syntax errors.",
        },
        note: "Visualization failed — see the error details above.",
      });
    } finally {
      setTraceLoading(false);
    }
  }

  async function handleMentor() {
    setMentor(null);
    setMentorLoading(true);
    setRightTab("mentor");
    const result = await guard("AI Mentor", () =>
      fetchCodingMentor({
        problem_id: problemId,
        code: codeRef.current,
        stage: "code",
      }),
    );
    if (result) setMentor(result);
    setMentorLoading(false);
  }

  async function handleSave(kind: "bookmark" | "solution") {
    const saved = await guard("Save", () =>
      saveCodeLibraryItem({
        kind,
        problem_id: problemId,
        title: session?.problem.title ?? "Untitled",
        language: languageRef.current,
        code: codeRef.current,
        tags: session?.problem.tags ?? [],
      }),
    );
    if (saved) {
      setLibrary((prev) => [saved, ...prev]);
      setSavedMsg(`${kind === "bookmark" ? "Bookmarked" : "Solution saved"} ✓`);
      window.setTimeout(() => setSavedMsg(null), 2000);
    }
  }

  async function handleDeleteSaved(itemId: number) {
    await guard("Delete", () => deleteCodeLibraryItem(itemId));
    setLibrary((prev) => prev.filter((item) => item.id !== itemId));
  }

  function handleUpload(file: File | null) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const loaded = String(reader.result ?? "");
      setCode(loaded);
      codeRef.current = loaded;
      writeLS(WS_KEYS.code(problemId), loaded);
    };
    reader.readAsText(file);
  }

  function handleDownload() {
    const blob = new Blob([codeRef.current], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    const ext: Record<CodingLanguageValue, string> = {
      python: "py", java: "java", c: "c", cpp: "cpp", javascript: "js",
    };
    anchor.download = `${session?.problem.slug ?? "solution"}.${ext[languageRef.current] ?? "txt"}`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  function handleEditorMount(editor: unknown) {
    editorRef.current = editor;
    // Restore cursor position
    const savedLine = readLS<number>(WS_KEYS.cursorLine(problemId), 1);
    if (savedLine > 1) {
      const e = editor as {
        setPosition: (pos: { lineNumber: number; column: number }) => void;
        getModel: () => { getLineMaxColumn: (line: number) => number } | null;
      };
      const model = e.getModel?.();
      if (model) e.setPosition({ lineNumber: savedLine, column: model.getLineMaxColumn(savedLine) });
    }
  }

  function handleEditorChange(value: string | undefined) {
    const v = value ?? "";
    setCode(v);
    codeRef.current = v;
  }

  /* ─── Styling helpers ───────────────────────────────────────────────────── */
  const toolbarBtn = (active?: boolean) =>
    `inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500 ${
      active
        ? "bg-indigo-600 text-white shadow-sm shadow-indigo-500/30 hover:bg-indigo-500"
        : "bg-white/80 text-slate-700 shadow-sm border border-slate-200 hover:bg-slate-50 dark:bg-slate-800/80 dark:text-slate-200 dark:border-slate-700 dark:hover:bg-slate-700"
    }`;

  const tabBtn = (active: boolean) =>
    `flex-shrink-0 rounded-md px-3 py-1.5 text-[11px] font-semibold transition-all ${
      active
        ? "bg-indigo-500 text-white shadow-sm"
        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
    }`;

  const sideBtn = (active: boolean) =>
    `w-full flex items-center gap-2 rounded-lg px-2.5 py-2 text-[11px] font-semibold transition-all text-left ${
      active
        ? "bg-indigo-500/10 text-indigo-700 dark:text-indigo-300"
        : "text-slate-600 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800/50"
    }`;

  /* ─── Render ─────────────────────────────────────────────────────────────── */
  return (
    <div className="flex h-screen flex-col overflow-hidden bg-[#0f1117] text-slate-100">
      {/* ═══ TOP BAR ══════════════════════════════════════════════════════════ */}
      <header className="flex h-12 shrink-0 items-center justify-between border-b border-slate-800/60 bg-[#161b22] px-3 gap-2">
        {/* Left: branding + problem title */}
        <div className="flex items-center gap-3 min-w-0">
          <Link to="/coding" className="shrink-0 text-indigo-400 font-bold text-xs tracking-tight">
            LogicLens
          </Link>
          <span className="text-slate-700 dark:text-slate-600 select-none">›</span>
          {session ? (
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-100 leading-none">
                {session.problem.title}
              </p>
              <p className="text-[10px] text-slate-500 leading-none mt-0.5 capitalize">
                {session.problem.difficulty} · {session.problem.pattern_category}
              </p>
            </div>
          ) : (
            <div className="h-5 w-48 animate-pulse rounded bg-slate-800" />
          )}
        </div>

        {/* Center: toolbar */}
        <div className="flex items-center gap-1.5 flex-wrap justify-center">
          {/* Language picker */}
          <select
            value={language}
            onChange={(e) => {
              const v = e.target.value as CodingLanguageValue;
              setLanguage(v);
              languageRef.current = v;
            }}
            aria-label="Programming language"
            className="rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            {CODING_LANGUAGE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>

          {/* Action buttons */}
          <button
            type="button"
            onClick={() => void handleRun()}
            disabled={busy !== null}
            title="Run code (Ctrl+Enter)"
            className={`${toolbarBtn()} bg-emerald-600 text-white hover:bg-emerald-500 border-transparent`}
          >
            <Play className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Run</span>
          </button>
          <button
            type="button"
            onClick={() => void handleSubmit()}
            disabled={busy !== null}
            title="Submit (Ctrl+Shift+Enter)"
            className={`${toolbarBtn()} bg-indigo-600 text-white hover:bg-indigo-500 border-transparent`}
          >
            <Send className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Submit</span>
          </button>
          <button
            type="button"
            onClick={() => void handleVisualize()}
            disabled={busy !== null || traceLoading}
            title="Step-by-step execution visualizer"
            className={`${toolbarBtn()} bg-violet-600 text-white hover:bg-violet-500 border-transparent`}
          >
            <Eye className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">{traceLoading ? "Loading…" : "Visualize"}</span>
          </button>
          <button
            type="button"
            onClick={() => void handleMentor()}
            disabled={busy !== null}
            title="AI Mentor guidance"
            className={`${toolbarBtn()}`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span className="hidden md:inline">Mentor</span>
          </button>
          <button
            type="button"
            onClick={() => void handleHint()}
            disabled={busy !== null}
            title="Get a hint"
            className={`${toolbarBtn()}`}
          >
            <Lightbulb className="h-3.5 w-3.5" />
            <span className="hidden md:inline">Hint</span>
          </button>
          <button
            type="button"
            onClick={() => void handleAnalyze()}
            disabled={busy !== null || analysisLoading}
            title="Analyze code (Syntax, Logic, Runtime, Output, Edge Cases, Best Practices)"
            className={`${toolbarBtn(rightTab === "analysis")}`}
          >
            <Bug className="h-3.5 w-3.5" />
            <span className="hidden md:inline">{analysisLoading ? "Analyzing…" : "Analyze"}</span>
          </button>
        </div>

        {/* Right: utilities */}
        <div className="flex items-center gap-1.5 shrink-0">
          {savedMsg && (
            <span className="rounded-full bg-emerald-500/20 px-2.5 py-1 text-[10px] font-semibold text-emerald-400 border border-emerald-500/30">
              {savedMsg}
            </span>
          )}
          <button
            type="button"
            onClick={() => setShowSettings((v) => !v)}
            aria-label="Editor settings"
            title="Editor settings"
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
          >
            <Settings className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => void logout()}
            aria-label="Sign out"
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-rose-400"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>

      {/* Nav bar */}
      <div className="shrink-0 border-b border-slate-800/60 bg-[#161b22] overflow-x-auto">
        <div className="px-4 py-1">
          <AppNav />
        </div>
      </div>

      {/* Settings dropdown */}
      {showSettings && (
        <div className="absolute right-4 top-16 z-50 w-56 rounded-xl border border-slate-700 bg-[#1c2128] p-4 shadow-2xl space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-300">Editor Settings</p>
            <button onClick={() => setShowSettings(false)} className="text-slate-500 hover:text-slate-200">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          <label className="flex items-center justify-between gap-2 text-[11px] text-slate-400">
            Font size
            <input
              type="number"
              min={10}
              max={22}
              value={fontSize}
              onChange={(e) => setFontSize(Number(e.target.value))}
              className="w-14 rounded bg-slate-800 border border-slate-700 px-2 py-0.5 text-center text-slate-200"
            />
          </label>
          <label className="flex items-center gap-2 text-[11px] text-slate-400 cursor-pointer">
            <input type="checkbox" checked={wordWrap} onChange={(e) => setWordWrap(e.target.checked)} />
            Word wrap
          </label>
          <label className="flex items-center gap-2 text-[11px] text-slate-400 cursor-pointer">
            <input type="checkbox" checked={minimap} onChange={(e) => setMinimap(e.target.checked)} />
            Minimap
          </label>
        </div>
      )}

      {/* ═══ MAIN IDE BODY ════════════════════════════════════════════════════ */}
      <div className="flex flex-1 min-h-0 overflow-hidden">
        {/* Left sidebar toggle */}
        <aside
          className={`flex flex-col border-r border-slate-800/60 bg-[#161b22] transition-all duration-200 ${
            sideOpen ? "w-44 shrink-0" : "w-0 overflow-hidden"
          }`}
        >
          <div className="flex flex-col gap-0.5 p-2">
            {(
              [
                ["problems", "Problems"],
                ["custom", "Custom"],
                ["debug", "Debug Code"],
                ["history", "History"],
                ["bookmarks", "Bookmarks"],
                ["solutions", "Solutions"],
              ] as Array<[SideTab, string]>
            ).map(([tab, label]) => (
              <button key={tab} type="button" onClick={() => setSideTab(tab)} className={sideBtn(sideTab === tab)}>
                {label}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto border-t border-slate-800/40 p-2 space-y-1 text-[11px]">
            {sideTab === "problems" && (
              <>
                <Link to="/coding/problems" className="block rounded px-2 py-1.5 text-indigo-400 hover:bg-slate-800">Problem Bank →</Link>
                <Link to="/problems" className="block rounded px-2 py-1.5 text-slate-500 hover:bg-slate-800">Classic library →</Link>
              </>
            )}
            {sideTab === "custom" && (
              <Link to="/coding/custom" className="block rounded px-2 py-1.5 text-indigo-400 hover:bg-slate-800">New custom problem →</Link>
            )}
            {sideTab === "debug" && (
              <Link to="/coding/debug" className="block rounded px-2 py-1.5 text-indigo-400 hover:bg-slate-800">Open debug studio →</Link>
            )}
            {sideTab === "history" && (
              <ul className="space-y-1">
                {(replays?.items ?? []).slice(0, 10).map((r) => (
                  <li key={r.id}>
                    <button
                      type="button"
                      onClick={() => navigate(`/coding/workspace/${r.problem_id}`)}
                      className="w-full truncate rounded px-2 py-1.5 text-left text-slate-400 hover:bg-slate-800"
                    >
                      {r.problem_title}
                    </button>
                  </li>
                ))}
                {!replays?.items?.length && <li className="text-slate-600 px-2">No history yet.</li>}
              </ul>
            )}
            {(sideTab === "bookmarks" || sideTab === "solutions") && (
              <div className="space-y-1">
                {library
                  .filter((item) => item.kind === (sideTab === "bookmarks" ? "bookmark" : "solution"))
                  .slice(0, 10)
                  .map((item) => (
                    <div key={item.id} className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => { setCode(item.code); codeRef.current = item.code; }}
                        className="flex-1 truncate rounded px-2 py-1 text-left text-slate-400 hover:bg-slate-800"
                      >
                        {item.title}
                      </button>
                      <button type="button" onClick={() => void handleDeleteSaved(item.id)} className="text-slate-600 hover:text-rose-400 p-1" aria-label="Remove">×</button>
                    </div>
                  ))}
                <button
                  type="button"
                  onClick={() => void handleSave(sideTab === "bookmarks" ? "bookmark" : "solution")}
                  className="flex items-center gap-1.5 w-full rounded px-2 py-1.5 text-slate-400 hover:bg-slate-800 hover:text-indigo-400"
                >
                  <Save className="h-3 w-3" />
                  Save current code
                </button>
              </div>
            )}
          </div>
        </aside>

        {/* Sidebar toggle button */}
        <button
          type="button"
          onClick={() => setSideOpen((v) => !v)}
          aria-label={sideOpen ? "Close sidebar" : "Open sidebar"}
          className="shrink-0 w-5 hover:bg-slate-800/50 flex items-center justify-center text-slate-600 hover:text-slate-300 transition-colors"
        >
          <ChevronDown className={`h-3 w-3 transition-transform ${sideOpen ? "-rotate-90" : "rotate-90"}`} />
        </button>

        {/* Center + Right panels */}
        <SplitPane
          storageKey={WS_KEYS.splitLeft}
          initialLeftPercent={56}
          minLeftPercent={30}
          maxLeftPercent={80}
          left={
            <div className="flex h-full min-h-0 flex-col overflow-hidden">
              {/* Editor toolbar */}
              <div className="flex shrink-0 items-center gap-1 border-b border-slate-800/60 bg-[#1c2128] px-2 py-1.5">
                <button
                  type="button"
                  title="Format document (Shift+Alt+F)"
                  onClick={() =>
                    (editorRef.current as { getAction: (id: string) => { run: () => void } | null })
                      ?.getAction("editor.action.formatDocument")?.run()
                  }
                  className="rounded px-2 py-1 text-[10px] font-medium text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                >
                  Format
                </button>
                <button
                  type="button"
                  title="Copy code"
                  onClick={() => void navigator.clipboard.writeText(codeRef.current)}
                  className="flex items-center gap-1 rounded px-2 py-1 text-[10px] font-medium text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                >
                  <Copy className="h-3 w-3" />Copy
                </button>
                <label className="flex cursor-pointer items-center gap-1 rounded px-2 py-1 text-[10px] font-medium text-slate-400 hover:bg-slate-700 hover:text-slate-200">
                  <Upload className="h-3 w-3" />Upload
                  <input type="file" accept=".py,.java,.c,.cpp,.js,.ts,.txt" className="hidden" onChange={(e) => handleUpload(e.target.files?.[0] ?? null)} />
                </label>
                <button
                  type="button"
                  title="Download file"
                  onClick={handleDownload}
                  className="flex items-center gap-1 rounded px-2 py-1 text-[10px] font-medium text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                >
                  <Download className="h-3 w-3" />Download
                </button>
                <button
                  type="button"
                  title="Reset to starter template"
                  onClick={() => {
                    const starter = session?.problem.starter_template ?? "# Write your solution here\n";
                    setCode(starter);
                    codeRef.current = starter;
                  }}
                  className="flex items-center gap-1 rounded px-2 py-1 text-[10px] font-medium text-slate-400 hover:bg-slate-700 hover:text-rose-400"
                >
                  <RotateCcw className="h-3 w-3" />Reset
                </button>
                <div className="ml-auto flex items-center gap-2 text-[9px] text-slate-600">
                  <span>Ctrl+S save</span>
                  <span>·</span>
                  <span>Ctrl+Enter run</span>
                  <span>·</span>
                  <span>Ctrl+Shift+Enter submit</span>
                </div>
              </div>

              {/* Monaco */}
              <div className="flex-1 min-h-0">
                <Editor
                  height="100%"
                  language={MONACO_LANG[language] ?? "python"}
                  value={code}
                  onChange={handleEditorChange}
                  theme="vs-dark"
                  onMount={handleEditorMount}
                  loading={
                    <div className="flex h-full items-center justify-center bg-[#1e1e1e] text-sm text-slate-500">
                      Loading editor…
                    </div>
                  }
                  options={{
                    fontSize,
                    minimap: { enabled: minimap },
                    scrollBeyondLastLine: false,
                    wordWrap: wordWrap ? "on" : "off",
                    folding: true,
                    foldingHighlight: true,
                    bracketPairColorization: { enabled: true },
                    formatOnType: true,
                    formatOnPaste: true,
                    tabSize: 4,
                    insertSpaces: true,
                    renderValidationDecorations: "on",
                    autoClosingBrackets: "always",
                    autoClosingQuotes: "always",
                    mouseWheelZoom: true,
                    multiCursorModifier: "alt",
                    smoothScrolling: true,
                    cursorSmoothCaretAnimation: "on",
                    renderWhitespace: "none",
                    padding: { top: 8, bottom: 8 },
                  }}
                />
              </div>
              {/* Collapsible User Input (stdin) panel — auto-expands when input() detected */}
              <div className="shrink-0 border-t border-slate-800/70 bg-[#161b22]">
                <button
                  type="button"
                  onClick={() => setShowStdinPanel((prev) => !prev)}
                  className="flex w-full items-center justify-between px-3 py-1.5 text-[11px] font-semibold text-slate-300 transition hover:bg-slate-800/60"
                >
                  <span className="flex items-center gap-2">
                    <span>User Input (stdin)</span>
                    {needsInput && (
                      <span className="rounded-full border border-amber-500/35 bg-amber-500/15 px-2 py-0.5 text-[9px] font-bold tracking-wide text-amber-300 uppercase">
                        input() detected
                      </span>
                    )}
                    {userStdin.trim().length > 0 && (
                      <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                        {userStdin.split("\n").length} line(s)
                      </span>
                    )}
                  </span>
                  <ChevronDown
                    className={`h-3.5 w-3.5 text-slate-400 transition-transform ${
                      showStdinPanel ? "rotate-180" : ""
                    }`}
                  />
                </button>
                {showStdinPanel && (
                  <div className="ll-fade-in border-t border-slate-800/60 p-2.5">
                    <textarea
                      value={userStdin}
                      onChange={(e) => setUserStdin(e.target.value)}
                      rows={3}
                      spellCheck={false}
                      placeholder={"Enter one input value per line, e.g.\nAda\n21"}
                      aria-label="Standard input (stdin)"
                      className="w-full resize-y rounded-lg border border-slate-700 bg-[#0d1117] px-3 py-2 font-mono text-xs text-slate-100 placeholder-slate-600 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
                    />
                  </div>
                )}
              </div>
            </div>
          }
          right={
            <div className="flex h-full min-h-0 flex-col overflow-hidden bg-[#0d1117]">
              {/* Right-panel tab bar */}
              <div className="flex shrink-0 items-center gap-0.5 overflow-x-auto border-b border-slate-800/60 bg-[#161b22] px-2 py-1.5">
                {(
                  [
                    ["console", "Console"],
                    ["visualizer", "Visualizer"],
                    ["analysis", "AI Analysis"],
                    ["mentor", "Mentor"],
                    ["attempts", "History"],
                  ] as Array<[RightTab, string]>
                ).map(([tab, label]) => (
                  <button
                    key={tab}
                    type="button"
                    onClick={() => setRightTab(tab)}
                    className={tabBtn(rightTab === tab)}
                  >
                    {label}
                    {tab === "console" && (runResult || submitResult) && (
                      <span className={`ml-1.5 h-1.5 w-1.5 rounded-full inline-block ${
                        (submitResult?.evaluation_status ?? runResult?.status) === "accepted"
                          ? "bg-emerald-400"
                          : "bg-rose-400"
                      }`} />
                    )}
                    {tab === "visualizer" && traceLoading && (
                      <span className="ml-1.5 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-violet-400" />
                    )}
                    {tab === "analysis" && analysisLoading && (
                      <span className="ml-1.5 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-indigo-400" />
                    )}
                  </button>
                ))}
                <div className="ml-auto flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => void handleSave("bookmark")}
                    title="Bookmark current code"
                    className="rounded p-1.5 text-slate-500 hover:text-amber-400 hover:bg-slate-800"
                    aria-label="Bookmark"
                  >
                    <BookMarked className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {/* Hint toast */}
              {hintClue && (
                <div className="mx-3 mt-2 flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2.5">
                  <Lightbulb className="h-3.5 w-3.5 text-amber-400 mt-0.5 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-[9px] font-bold uppercase tracking-wider text-amber-500">Hint Level {hintClue.level}/6</p>
                    <p className="text-xs text-amber-200 mt-0.5">{hintClue.text}</p>
                  </div>
                  <button onClick={() => setHintClue(null)} className="text-amber-600 hover:text-amber-400 shrink-0"><X className="h-3 w-3" /></button>
                </div>
              )}

              {/* Panel content (vertically resizable console area) */}
              <div
                className="min-h-[260px] flex-1 overflow-auto"
                style={{ minHeight: `${Math.min(consoleHeight, 480)}px` }}
              >
                {rightTab === "console" && (
                  <ExecutionConsole
                    runResult={runResult}
                    submitResult={submitResult}
                    debugError={debugError}
                    busy={busy === "Run" || busy === "Submit"}
                  />
                )}
                {rightTab === "visualizer" && (
                  <div className="space-y-4 p-2">
                    <div className="flex items-center justify-between px-2 pt-1 text-[11px] text-slate-400">
                      <span>Real-time pattern visualization while coding</span>
                      <label className="flex cursor-pointer items-center gap-1.5 font-semibold text-indigo-300">
                        <input
                          type="checkbox"
                          checked={liveVizEnabled}
                          onChange={(e) => setLiveVizEnabled(e.target.checked)}
                          className="accent-indigo-500"
                        />
                        Live Viz
                      </label>
                    </div>
                    <ExecutionVisualizer trace={trace} loading={traceLoading} highlightedLine={null} />
                    {liveVizEnabled && (
                      <ConceptVisualizer
                        hintText={`${liveCodeSample} ${session?.problem.pattern_category ?? ""}`}
                        compact
                        label="Live Structure & Algorithm Preview"
                      />
                    )}
                  </div>
                )}
                {rightTab === "analysis" && (
                  <AnalysisPanel analysis={analysis} loading={analysisLoading} />
                )}
                {rightTab === "mentor" && (
                  <MentorPanel mentor={mentor} loading={mentorLoading} />
                )}
                {rightTab === "attempts" && (
                  <AttemptsHistory
                    problemId={problemId}
                    currentCode={code}
                    onLoadAttempt={(loadedCode, loadedLang) => {
                      setCode(loadedCode);
                      codeRef.current = loadedCode;
                      setLanguage(loadedLang);
                      languageRef.current = loadedLang;
                    }}
                  />
                )}
              </div>
              {/* Drag handle to resize vertical height */}
              <div
                role="separator"
                aria-orientation="horizontal"
                title="Drag to resize output pane height"
                onMouseDown={() => {
                  resizingConsoleRef.current = true;
                }}
                className="flex h-2 shrink-0 cursor-row-resize items-center justify-center border-t border-slate-800 bg-[#161b22] transition hover:bg-indigo-500/20"
              >
                <span className="h-0.5 w-10 rounded-full bg-slate-600" />
              </div>
            </div>
          }
        />
      </div>

      {/* ═══ FOOTER: problem statement + reveal ════════════════════════════ */}
      {session && (
        <footer className="shrink-0 border-t border-slate-800/60 bg-[#161b22]">
          <div className="mx-auto flex max-w-full flex-wrap items-start justify-between gap-3 px-4 py-2.5">
            <div className="min-w-0 flex-1 max-w-3xl">
              <p className="text-xs font-semibold text-slate-200 leading-none">{session.problem.title}</p>
              <p className="mt-1 text-[11px] text-slate-400 line-clamp-2">{session.problem.description}</p>
              <div className="mt-1.5 flex flex-wrap gap-1">
                {session.problem.tags.map((tag) => (
                  <span key={tag} className="rounded-full bg-slate-800 border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400">
                    {tag}
                  </span>
                ))}
              </div>
            </div>
            <RevealSolution problemId={session.problem.id} hasSolution={session.problem.has_solution} />
          </div>
        </footer>
      )}

      {/* Error banner */}
      {error && (
        <div
          role="alert"
          className="shrink-0 flex items-center gap-2 border-t border-rose-500/30 bg-rose-500/10 px-4 py-2"
        >
          <span className="text-sm text-rose-300 flex-1">{error}</span>
          <button onClick={() => setError(null)} className="text-rose-500 hover:text-rose-300">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Loading overlay */}
      {loading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0f1117]/80 backdrop-blur-sm">
          <div className="rounded-2xl border border-slate-700 bg-[#161b22] px-8 py-6 text-center shadow-2xl">
            <div className="mx-auto mb-3 h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
            <p className="text-sm font-medium text-slate-300">Loading workspace…</p>
          </div>
        </div>
      )}
    </div>
  );
}

/* ─── Error analysis helper ─────────────────────────────────────────────── */
const ERROR_DB: Record<string, { what: string; why: string; guidance: string }> = {
  TypeError: {
    what: "TypeError — incompatible types in an operation.",
    why: "Python requires both sides of an operator to be compatible types.",
    guidance: "Check the types of your variables. Use int(), str(), or float() to convert explicitly before the operation.",
  },
  IndexError: {
    what: "IndexError — index out of range.",
    why: "You accessed a position that doesn't exist in the list or string.",
    guidance: "Check len(sequence) before accessing. The last valid index is always len−1.",
  },
  KeyError: {
    what: "KeyError — dictionary key not found.",
    why: "The key you accessed doesn't exist in the dictionary.",
    guidance: "Use dict.get(key, default) or check with 'if key in dict' before accessing.",
  },
  NameError: {
    what: "NameError — variable or function not defined.",
    why: "You used a name before it was defined, or there's a spelling mistake.",
    guidance: "Define the variable before using it. Check spelling and capitalization carefully.",
  },
  AttributeError: {
    what: "AttributeError — object has no such attribute.",
    why: "The object doesn't support the method or attribute you called.",
    guidance: "Print type(obj) to confirm what type you have, then check the docs for valid attributes.",
  },
  ValueError: {
    what: "ValueError — invalid value for the operation.",
    why: "The value is the right type but has an invalid value (e.g. int('abc')).",
    guidance: "Validate the value before converting. Use try/except for user input.",
  },
  IndentationError: {
    what: "IndentationError — wrong indentation.",
    why: "Python uses indentation to define blocks. Inconsistent spacing causes this.",
    guidance: "Use 4 spaces consistently. Never mix tabs and spaces.",
  },
  SyntaxError: {
    what: "SyntaxError — invalid Python syntax.",
    why: "The code could not be parsed as valid Python.",
    guidance: "Check for missing colons (:), mismatched brackets, or incorrect keywords.",
  },
  ZeroDivisionError: {
    what: "ZeroDivisionError — division by zero.",
    why: "The denominator in a division is zero.",
    guidance: "Add a guard: if divisor != 0: ... before dividing.",
  },
  ImportError: {
    what: "ImportError — module not found.",
    why: "The module name is wrong or the package isn't installed.",
    guidance: "Check the module name spelling. Standard library modules don't need installation.",
  },
  RecursionError: {
    what: "RecursionError — maximum recursion depth exceeded.",
    why: "Your recursive function never reaches a base case.",
    guidance: "Ensure every recursive call moves closer to the base case. Add print statements to trace the calls.",
  },
};

function buildDebugError(stderr: string, executionStatus: string): DebugErrorInfo {
  const matchedType = Object.keys(ERROR_DB).find((type) => stderr.includes(type));
  const lineMatch = stderr.match(/line (\d+)/i);
  const lineInfo = lineMatch ? ` (line ${lineMatch[1]})` : "";
  const db = matchedType ? ERROR_DB[matchedType] : null;

  if (db) {
    return {
      what: db.what,
      where: `${executionStatus.replace("_", " ")}${lineInfo}`,
      why: db.why,
      guidance: db.guidance,
    };
  }

  const summary = stderr.split("\n").filter(Boolean).slice(-3).join(" ");
  return {
    what: `Execution failed with status: ${executionStatus.replace("_", " ")}.`,
    where: lineInfo ? `Error${lineInfo}` : "See stderr output.",
    why: summary || "An unexpected error terminated the program.",
    guidance: "Use Analyze Code for detailed findings, then apply Hint level 1 for a targeted clue.",
  };
}
