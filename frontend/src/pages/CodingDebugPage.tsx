import { useState } from "react";
import Editor from "@monaco-editor/react";
import { Bug, Eye, Lightbulb, LogOut, Moon, Play, Sparkles, Sun } from "lucide-react";
import { extractApiError } from "../api/client";
import {
  backendVisualize,
  debugAnalyze,
  debugExplain,
  debugHint,
  debugRun,
} from "../api/coding";
import { AppNav } from "../components/AppNav";
import { AnalysisPanel } from "../components/coding/AnalysisPanel";
import { ExecutionVisualizer } from "../components/coding/ExecutionVisualizer";
import { SplitPane } from "../components/coding/SplitPane";
import { ConceptVisualizer } from "../components/viz/ConceptVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import {
  CODING_LANGUAGE_OPTIONS,
  type CodingLanguageValue,
  type DebugAnalyzeResponse,
  type DebugExplainResponse,
  type DebugHintResponse,
  type DebugVisualizeResponse,
} from "../types/coding";
import type { ExecutionResultResponse } from "../types/workspace";
import { runPyodideTrace } from "../utils/pyodideTrace";

const MONACO_LANG: Record<string, string> = {
  python: "python",
  java: "java",
  c: "c",
  cpp: "cpp",
  javascript: "javascript",
};

export function CodingDebugPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();

  const [statement, setStatement] = useState("");
  const [code, setCode] = useState("# Paste the code that misbehaves\n");
  const [language, setLanguage] = useState<CodingLanguageValue>("python");
  const [sampleInput, setSampleInput] = useState("");
  const [expectedOutput, setExpectedOutput] = useState("");

  const [analysis, setAnalysis] = useState<DebugAnalyzeResponse | null>(null);
  const [explanation, setExplanation] = useState<DebugExplainResponse | null>(null);
  const [hints, setHints] = useState<DebugHintResponse[]>([]);
  const [runResult, setRunResult] = useState<ExecutionResultResponse | null>(null);
  const [trace, setTrace] = useState<DebugVisualizeResponse | null>(null);
  const [traceLoading, setTraceLoading] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  async function handleAnalyze() {
    setAnalysis(null);
    const result = await guard("Analyze", () =>
      debugAnalyze({
        code,
        language,
        problem_statement: statement || null,
        sample_input: sampleInput || null,
        expected_output: expectedOutput || null,
      })
    );
    if (result) setAnalysis(result);
  }

  async function handleHint(level: number, reveal = false) {
    const result = await guard(`Hint ${level}`, () =>
      debugHint({
        code,
        language,
        level,
        problem_statement: statement || null,
        analysis_summary: analysis?.summary ?? null,
        reveal_code: reveal,
      })
    );
    if (result) setHints((current) => [...current, result]);
  }

  async function handleExplain() {
    setExplanation(null);
    const result = await guard("Explain", () =>
      debugExplain({ code, language, problem_statement: statement || null })
    );
    if (result) setExplanation(result);
  }

  async function handleRun() {
    setRunResult(null);
    setTrace(null);
    const result = await guard("Run", () =>
      debugRun({
        code,
        language,
        sample_input: sampleInput || null,
        expected_output: expectedOutput || null,
      })
    );
    if (result) setRunResult(result);
    void handleVisualize();
  }

  async function handleVisualize() {
    setTrace(null);
    setTraceLoading(true);
    try {
      if (language === "python") {
        const pyodideTrace = await runPyodideTrace(code, sampleInput);
        setTrace(pyodideTrace);
        return;
      }
      setTrace(
        await backendVisualize({ code, language, sample_input: sampleInput || null })
      );
    } catch (err) {
      setError(extractApiError(err, "Visualization failed."));
    } finally {
      setTraceLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              Coding Workspace · Debug
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Debug Existing Code</h1>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select value={language} onChange={(e) => setLanguage(e.target.value as CodingLanguageValue)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
              {CODING_LANGUAGE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
            {[
              { label: "Analyze Code", icon: <Bug className="h-3.5 w-3.5" />, onClick: () => void handleAnalyze() },
              { label: "Visualize Execution", icon: <Eye className="h-3.5 w-3.5" />, onClick: () => void handleVisualize() },
              { label: "Run", icon: <Play className="h-3.5 w-3.5" />, onClick: () => void handleRun() },
              { label: "Fix With Hint", icon: <Lightbulb className="h-3.5 w-3.5" />, onClick: () => void handleHint(Math.min(6, hints.length + 1)) },
              { label: "AI Explain", icon: <Sparkles className="h-3.5 w-3.5" />, onClick: () => void handleExplain() },
            ].map((action) => (
              <button key={action.label} type="button" onClick={action.onClick}
                disabled={busy !== null}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
                {action.icon}{action.label}
              </button>
            ))}
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void logout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 sm:text-sm">
              <LogOut className="h-4 w-4" />Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-[1600px] px-4 pb-3 sm:px-6"><AppNav /></div>
      </header>

      <main className="mx-auto flex w-full max-w-[1600px] flex-1 flex-col gap-3 px-4 py-4 sm:px-6">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        <div className="grid gap-3 lg:grid-cols-3">
          <label className="flex flex-col gap-1 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Problem Statement (optional)
            <textarea value={statement} onChange={(e) => setStatement(e.target.value)} rows={2}
              className="rounded-lg border border-slate-200 bg-white p-2 text-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200" />
          </label>
          <label className="flex flex-col gap-1 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            User Input / stdin (multiline)
            <textarea value={sampleInput} onChange={(e) => setSampleInput(e.target.value)} rows={2}
              placeholder={"Ada\n21"}
              className="resize-y rounded-lg border border-slate-200 bg-white p-2 font-mono text-xs dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200" />
          </label>
          <label className="flex flex-col gap-1 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Expected Output (optional)
            <input value={expectedOutput} onChange={(e) => setExpectedOutput(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white p-2 text-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200" />
          </label>
        </div>

        <SplitPane
          storageKey="logiclens.debug.split"
          left={
            <div className="flex h-full min-h-[420px] flex-col overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-800">
              <Editor
                height="100%"
                language={MONACO_LANG[language] ?? "python"}
                value={code}
                onChange={(value) => setCode(value ?? "")}
                theme={isDark ? "vs-dark" : "vs"}
                options={{ fontSize: 13, minimap: { enabled: false }, scrollBeyondLastLine: false }}
              />
            </div>
          }
          right={
            <div className="flex h-full min-h-[420px] flex-col gap-3 overflow-auto rounded-2xl border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900/80">
              <ExecutionVisualizer trace={trace} loading={traceLoading} />

              <AnalysisPanel analysis={analysis} loading={busy === "Analyze"} />

              {/* Pattern visualization — auto-detected from analysis summary + code */}
              {(analysis || statement) && (
                <div className="rounded-xl border border-violet-500/25 bg-violet-500/5 p-3">
                  <p className="mb-2 text-[9px] font-bold uppercase tracking-wider text-violet-500">
                    Pattern Visualization
                  </p>
                  <ConceptVisualizer
                    hintText={`${statement} ${analysis?.summary ?? ""} ${code.slice(0, 200)}`}
                    compact
                    label="Underlying Algorithm Pattern"
                  />
                </div>
              )}

              {explanation && (
                <section className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-3">
                  <p className="text-[10px] font-semibold uppercase text-indigo-600">AI Explain</p>
                  <p className="mt-1 text-xs">{explanation.explanation}</p>
                </section>
              )}

              {hints.length > 0 && (
                <section className="space-y-2">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Hint ladder</p>
                  {hints.map((hint, index) => (
                    <div key={`${hint.level}-${index}`} className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-2.5">
                      <p className="text-[10px] font-bold text-amber-700 dark:text-amber-300">Level {hint.level}/6</p>
                      <p className="text-xs">{hint.clue}</p>
                      {hint.correction?.how_to_correct && (
                        <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-300">
                          Fix: {hint.correction.how_to_correct}
                        </p>
                      )}
                      {hint.code && (
                        <pre className="mt-1 overflow-x-auto rounded-lg bg-slate-950 p-2 text-[11px] text-slate-100">{hint.code}</pre>
                      )}
                    </div>
                  ))}
                  {hints[hints.length - 1]?.level === 5 && (
                    <button type="button" onClick={() => void handleHint(6, true)}
                      className="rounded-lg bg-rose-500 px-3 py-1.5 text-[11px] font-semibold text-white">
                      Reveal Corrected Code (level 6)
                    </button>
                  )}
                </section>
              )}

              {runResult && (
                <section className="rounded-xl border border-slate-200 p-3 dark:border-slate-700">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Run result</p>
                  <p className="text-xs">status: {runResult.status} · {runResult.passed}/{runResult.total} passed · provider {runResult.provider}</p>
                  <pre className="mt-1 overflow-x-auto rounded-lg bg-slate-950 p-2 text-[11px] text-slate-100">{runResult.stdout || "—"}</pre>
                </section>
              )}
            </div>
          }
        />
      </main>
    </div>
  );
}
