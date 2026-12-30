import { useEffect, useRef } from "react";
import { CheckCircle2, Clock, Cpu, Loader2, Terminal, XCircle } from "lucide-react";
import { VisualDiffPanel } from "../viz/VisualDiffPanel";
import type { ExecutionResultResponse, SubmitResultResponse } from "../../types/workspace";

interface ExecutionConsoleProps {
  runResult: ExecutionResultResponse | null;
  submitResult: SubmitResultResponse | null;
  debugError: DebugErrorInfo | null;
  busy: boolean;
}

export interface DebugErrorInfo {
  what: string;
  where: string;
  why: string;
  guidance: string;
}

const STATUS_BADGE: Record<string, string> = {
  accepted: "border-emerald-500/35 bg-emerald-500/15 text-emerald-300",
  wrong_answer: "border-rose-500/35 bg-rose-500/15 text-rose-300",
  runtime_error: "border-rose-500/35 bg-rose-500/15 text-rose-300",
  timeout: "border-amber-500/35 bg-amber-500/15 text-amber-300",
  compile_error: "border-amber-500/35 bg-amber-500/15 text-amber-300",
  partial: "border-amber-500/35 bg-amber-500/15 text-amber-300",
  rejected: "border-rose-500/35 bg-rose-500/15 text-rose-300",
};

export function ExecutionConsole({
  runResult,
  submitResult,
  debugError,
  busy,
}: ExecutionConsoleProps) {
  const execution = submitResult?.execution ?? runResult;
  const scrollEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [execution, submitResult, debugError, busy]);

  if (busy) {
    return (
      <div className="flex min-h-[260px] w-full flex-col items-center justify-center gap-3 bg-[#0d1117] p-6 text-slate-300">
        <Loader2 className="h-6 w-6 animate-spin text-indigo-400" />
        <p className="text-xs font-medium tracking-wide text-slate-400">
          Running code in isolated environment…
        </p>
        <div className="mt-2 w-full max-w-md space-y-2">
          <div className="ll-skeleton h-3 w-3/4 rounded" />
          <div className="ll-skeleton h-3 w-1/2 rounded" />
        </div>
      </div>
    );
  }

  if (!execution && !debugError) {
    return (
      <div className="flex min-h-[260px] w-full flex-col items-center justify-center gap-2 bg-[#0d1117] px-6 py-10 text-center">
        <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-slate-800 bg-slate-900 text-slate-500">
          <Terminal className="h-5 w-5" />
        </span>
        <p className="text-sm font-medium text-slate-300">Output Console Ready</p>
        <p className="max-w-xs text-xs text-slate-500">
          Press <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-slate-300">Ctrl+Enter</span>{" "}
          to Run or <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-slate-300">Ctrl+Shift+Enter</span>{" "}
          to Submit.
        </p>
      </div>
    );
  }

  return (
    <div className="ll-fade-in w-full space-y-4 bg-[#0d1117] p-4 font-mono text-slate-100">
      {/* Execution summary bar */}
      {execution && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-[#161b22] px-4 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                STATUS_BADGE[execution.status] ?? "border-slate-700 bg-slate-800 text-slate-300"
              }`}
            >
              {execution.status === "accepted" ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : (
                <XCircle className="h-3.5 w-3.5" />
              )}
              {execution.status.replace("_", " ")}
            </span>
            {execution.total > 0 && (
              <span className="text-slate-300">
                {execution.passed}/{execution.total} test case(s) passed
              </span>
            )}
            <span className="rounded bg-slate-800/80 px-2 py-0.5 text-[10px] text-slate-400">
              {execution.provider}
            </span>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-slate-400">
            {execution.time_ms !== null && (
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5 text-indigo-400" />
                {execution.time_ms.toFixed(1)} ms
              </span>
            )}
            {execution.memory_kb !== null && execution.memory_kb > 0 && (
              <span className="inline-flex items-center gap-1">
                <Cpu className="h-3.5 w-3.5 text-violet-400" />
                {(execution.memory_kb / 1024).toFixed(1)} MB
              </span>
            )}
          </div>
        </div>
      )}

      {/* Submit verdict banner */}
      {submitResult && (
        <section
          className={`ll-scale-in rounded-xl border p-3.5 font-sans ${
            STATUS_BADGE[submitResult.evaluation_status] ?? "border-slate-700 bg-slate-800/60"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-semibold">
              {submitResult.evaluation_status === "accepted" ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : (
                <XCircle className="h-4 w-4 text-rose-400" />
              )}
              {submitResult.verdict_summary}
            </p>
            <span className="rounded-full bg-black/25 px-2.5 py-0.5 text-[10px] font-bold uppercase">
              {submitResult.evaluation_status}
            </span>
          </div>
          {submitResult.difficulty_rating && (
            <p className="mt-1 text-xs opacity-80">
              Difficulty rating: {submitResult.difficulty_rating}
            </p>
          )}
        </section>
      )}

      {/* Structured terminal stdout */}
      {execution && (
        <section className="overflow-hidden rounded-xl border border-slate-800 bg-[#090c10]">
          <div className="flex items-center justify-between border-b border-slate-800/80 bg-[#161b22] px-3.5 py-1.5 font-sans text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
            <span>stdout</span>
            <span className="text-slate-500">
              {execution.stdout ? `${execution.stdout.split("\n").length} line(s)` : "empty"}
            </span>
          </div>
          <pre className="max-h-80 overflow-auto whitespace-pre-wrap break-words p-4 text-[13px] leading-relaxed text-emerald-300">
            {execution.stdout || <span className="text-slate-600">(no output)</span>}
          </pre>
        </section>
      )}

      {/* Structured terminal stderr */}
      {execution?.stderr && (
        <section className="ll-shake overflow-hidden rounded-xl border border-rose-500/35 bg-[#120b0e]">
          <div className="border-b border-rose-500/25 bg-rose-500/10 px-3.5 py-1.5 font-sans text-[10px] font-semibold tracking-wider text-rose-300 uppercase">
            stderr
          </div>
          <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words p-4 text-[13px] leading-relaxed text-rose-300">
            {execution.stderr}
          </pre>
        </section>
      )}

      {/* Helpful error breakdown */}
      {debugError && (
        <section className="space-y-2 rounded-xl border border-rose-500/35 bg-rose-500/5 p-4 font-sans text-xs">
          <p className="font-bold text-rose-300">Error Diagnosis</p>
          <p className="text-slate-300">
            <span className="font-semibold text-white">What:</span> {debugError.what}
          </p>
          <p className="text-slate-300">
            <span className="font-semibold text-white">Where:</span>{" "}
            <span className="font-mono text-rose-300">{debugError.where}</span>
          </p>
          <p className="text-slate-300">
            <span className="font-semibold text-white">Why:</span> {debugError.why}
          </p>
          <p className="rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-3 py-2 text-indigo-200">
            <span className="font-semibold">Next step:</span> {debugError.guidance}
          </p>
        </section>
      )}

      {/* Visible test cases */}
      {execution && execution.cases.length > 0 && (
        <section className="space-y-2 font-sans">
          <p className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Test Cases ({execution.passed}/{execution.total})
          </p>
          <div className="space-y-2">
            {execution.cases.map((testCase) => (
              <div
                key={testCase.index}
                className={`rounded-xl border px-3.5 py-2.5 text-xs ${
                  testCase.passed
                    ? "border-emerald-500/30 bg-emerald-500/5"
                    : "border-rose-500/30 bg-rose-500/5"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-200">Case #{testCase.index + 1}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      testCase.passed
                        ? "bg-emerald-500/20 text-emerald-300"
                        : "bg-rose-500/20 text-rose-300"
                    }`}
                  >
                    {testCase.passed ? "Passed" : "Failed"}
                  </span>
                </div>
                <div className="mt-2 grid gap-1.5 font-mono text-[11px] sm:grid-cols-3">
                  <div>
                    <p className="font-sans text-[10px] text-slate-500">Input</p>
                    <p className="text-slate-300">{testCase.input || "(empty)"}</p>
                  </div>
                  <div>
                    <p className="font-sans text-[10px] text-slate-500">Expected</p>
                    <p className="text-slate-300">{testCase.expected_output ?? "—"}</p>
                  </div>
                  <div>
                    <p className="font-sans text-[10px] text-slate-500">Actual</p>
                    <p className={testCase.passed ? "text-emerald-300" : "text-rose-300"}>
                      {testCase.actual_output ?? "—"}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Visual Wrong-Answer Diff Comparison (never show plain "Wrong Answer" alone) */}
      {execution && execution.cases.some((c) => !c.passed) && (
        <VisualDiffPanel
          failedCases={execution.cases.filter((c) => !c.passed)}
          hint={
            submitResult?.suggestions?.[0] ??
            "Open the Visualizer tab to trace your execution frame by frame and compare where your variables diverged."
          }
        />
      )}

      {/* Post-submit coaching breakdown */}
      {submitResult && (
        <div className="grid gap-3 font-sans sm:grid-cols-2">
          {submitResult.strengths.length > 0 && (
            <section className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-3">
              <p className="text-[10px] font-bold tracking-wider text-emerald-300 uppercase">
                Strengths
              </p>
              <ul className="mt-1.5 list-inside list-disc space-y-1 text-xs text-emerald-100/90">
                {submitResult.strengths.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </section>
          )}
          {submitResult.mistakes.length > 0 && (
            <section className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-3">
              <p className="text-[10px] font-bold tracking-wider text-rose-300 uppercase">
                Mistakes to Fix
              </p>
              <ul className="mt-1.5 list-inside list-disc space-y-1 text-xs text-rose-100/90">
                {submitResult.mistakes.map((m) => <li key={m}>{m}</li>)}
              </ul>
            </section>
          )}
          {submitResult.suggestions.length > 0 && (
            <section className="rounded-xl border border-indigo-500/25 bg-indigo-500/5 p-3">
              <p className="text-[10px] font-bold tracking-wider text-indigo-300 uppercase">
                Suggestions
              </p>
              <ul className="mt-1.5 list-inside list-disc space-y-1 text-xs text-indigo-100/90">
                {submitResult.suggestions.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </section>
          )}
          {submitResult.concepts_to_revise.length > 0 && (
            <section className="rounded-xl border border-violet-500/25 bg-violet-500/5 p-3">
              <p className="text-[10px] font-bold tracking-wider text-violet-300 uppercase">
                Concepts to Revise
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {submitResult.concepts_to_revise.map((concept) => (
                  <span
                    key={concept}
                    className="rounded-full bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-medium text-violet-200"
                  >
                    {concept}
                  </span>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      <div ref={scrollEndRef} />
    </div>
  );
}
