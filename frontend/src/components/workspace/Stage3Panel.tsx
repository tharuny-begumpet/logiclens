import { useState } from "react";
import { Link } from "react-router-dom";
import Editor from "@monaco-editor/react";
import { Film, NotebookPen, Play, Send, Sparkles, Terminal } from "lucide-react";
import { extractApiError } from "../../api/client";
import { runWorkspaceCode, submitWorkspaceCode } from "../../api/workspace";
import { ConceptVisualizer } from "../viz/ConceptVisualizer";
import type {
  CodeReviewResponse,
  ExecutionResultResponse,
  SubmitResultResponse,
  WorkspaceSessionResponse,
} from "../../types/workspace";

interface Stage3PanelProps {
  session: WorkspaceSessionResponse;
  onSessionChanged: () => void;
}

const MONACO_LANGUAGE: Record<string, string> = {
  python: "python",
  java: "java",
  c: "c",
  cpp: "cpp",
  javascript: "javascript",
};

const STATUS_LABELS: Record<string, string> = {
  accepted: "text-emerald-600 dark:text-emerald-300",
  wrong_answer: "text-rose-600 dark:text-rose-300",
  runtime_error: "text-rose-600 dark:text-rose-300",
  timeout: "text-amber-600 dark:text-amber-300",
  compile_error: "text-amber-600 dark:text-amber-300",
};

function ReviewRow({ label, comment, score }: { label: string; comment: string; score: number }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          {label}
        </p>
        <span className="text-sm font-semibold text-indigo-600 dark:text-indigo-300">
          {score.toFixed(1)}/100
        </span>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-indigo-500"
          style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
        />
      </div>
      <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">{comment}</p>
    </div>
  );
}

export function Stage3Panel({ session, onSessionChanged }: Stage3PanelProps) {
  const initialCode = session.last_code ?? session.problem.starter_template ?? "";
  const [code, setCode] = useState(initialCode);
  const [execution, setExecution] = useState<ExecutionResultResponse | null>(null);
  const [review, setReview] = useState<CodeReviewResponse | null>(null);
  const [submitInfo, setSubmitInfo] = useState<SubmitResultResponse | null>(null);
  const [busy, setBusy] = useState<"run" | "submit" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleRun() {
    setError(null);
    setBusy("run");
    try {
      setExecution(
        await runWorkspaceCode(session.problem.id, { language: session.language, code })
      );
    } catch (err) {
      setError(extractApiError(err, "Failed to run code."));
    } finally {
      setBusy(null);
    }
  }

  async function handleSubmit() {
    setError(null);
    setBusy("submit");
    try {
      const result = await submitWorkspaceCode(session.problem.id, {
        language: session.language,
        code,
      });
      setExecution(result.execution);
      setReview(result.review);
      setSubmitInfo(result);
      onSessionChanged();
    } catch (err) {
      setError(extractApiError(err, "Failed to submit code."));
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Stage 3 — Coding & AI Review
        </h2>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleRun()}
            disabled={busy !== null}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <Play className="h-3.5 w-3.5" />
            {busy === "run" ? "Running..." : "Run samples"}
          </button>
          <button
            type="button"
            onClick={() => void handleSubmit()}
            disabled={busy !== null}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {busy === "submit" ? "Submitting..." : "Submit solution"}
          </button>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-800">
        <Editor
          height="420px"
          language={MONACO_LANGUAGE[session.language] ?? "python"}
          value={code}
          onChange={(value) => setCode(value ?? "")}
          theme="vs-dark"
          options={{
            fontSize: 13,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            tabSize: 4,
          }}
          loading={
            <div className="flex h-full items-center justify-center bg-slate-900 text-sm text-slate-400">
              Loading editor...
            </div>
          }
        />
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-rose-500/10 px-3 py-2 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </p>
      )}

      {execution && (
        <article className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <Terminal className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
              Execution Output
            </p>
            <p className="flex flex-wrap items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
              <span className="rounded-full bg-slate-500/10 px-2.5 py-1 font-semibold">
                {execution.provider}
              </span>
              <span className={`font-semibold ${STATUS_LABELS[execution.status] ?? ""}`}>
                {execution.status.replace("_", " ")}
              </span>
              <span>
                {execution.passed}/{execution.total} passed
              </span>
            </p>
          </div>

          {execution.stdout && (
            <pre className="overflow-x-auto rounded-xl bg-slate-950 p-3 text-xs text-slate-100">
              {execution.stdout}
            </pre>
          )}
          {execution.stderr && (
            <pre className="overflow-x-auto rounded-xl bg-rose-500/10 p-3 text-xs text-rose-700 dark:text-rose-300">
              {execution.stderr}
            </pre>
          )}

          <ul className="space-y-1.5">
            {execution.cases.map((testCase) => (
              <li
                key={testCase.index}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-700"
              >
                <span className="font-mono text-slate-600 dark:text-slate-300">
                  in: {testCase.input || "(empty)"}
                </span>
                <span className="font-mono text-slate-500 dark:text-slate-400">
                  expected: {testCase.expected_output ?? "—"} · got: {testCase.actual_output ?? "—"}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 font-semibold ${
                    testCase.passed
                      ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                      : "bg-rose-500/15 text-rose-700 dark:text-rose-300"
                  }`}
                >
                  {testCase.passed ? "pass" : "fail"}
                </span>
              </li>
            ))}
          </ul>
        </article>
      )}

      {review && submitInfo && (
        <article className="space-y-3 rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-500/10 to-white p-4 shadow-sm dark:to-slate-900/80 dark:shadow-none">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <Sparkles className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
              AI Code Review
            </p>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              {review.source} · session {submitInfo.session_status.replace("_", " ")} · problem{" "}
              {submitInfo.problem_status.replace("_", " ")}
            </p>
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-200">{review.summary}</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <ReviewRow label="Logic" score={review.logic.score} comment={review.logic.comment} />
            <ReviewRow
              label="Optimization"
              score={review.optimization.score}
              comment={review.optimization.comment}
            />
            <ReviewRow
              label="Edge Cases"
              score={review.edge_cases.score}
              comment={review.edge_cases.comment}
            />
            <ReviewRow
              label="Best Practices"
              score={review.best_practices.score}
              comment={review.best_practices.comment}
            />
          </div>

          {submitInfo.prompts.view_replay && (
            <div className="flex flex-wrap items-center gap-2 border-t border-indigo-500/20 pt-3">
              <Link
                to="/replays"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-400"
              >
                <Film className="h-3.5 w-3.5" />
                View Logic Replay
              </Link>
              <Link
                to="/journal"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <NotebookPen className="h-3.5 w-3.5" />
                Add to Logic Journal
              </Link>
              {submitInfo.newly_unlocked_cards.map((pattern) => (
                <span
                  key={pattern}
                  className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300"
                >
                  <Sparkles className="h-3 w-3" />
                  New card unlocked: {pattern}
                </span>
              ))}
            </div>
          )}

          <div className="grid gap-3 border-t border-indigo-500/20 pt-3 sm:grid-cols-2">
            <div>
              <p className="text-[11px] font-semibold tracking-wide text-emerald-600 uppercase dark:text-emerald-300">
                ✅ Strengths
              </p>
              <ul className="mt-1.5 list-inside list-disc text-sm text-slate-700 dark:text-slate-200">
                {submitInfo.strengths.length > 0 ? (
                  submitInfo.strengths.map((item) => <li key={item}>{item}</li>)
                ) : (
                  <li>Keep building — strengths appear as sections mature.</li>
                )}
              </ul>
            </div>
            <div>
              <p className="text-[11px] font-semibold tracking-wide text-rose-600 uppercase dark:text-rose-300">
                ⚠ Mistakes
              </p>
              <ul className="mt-1.5 list-inside list-disc text-sm text-slate-700 dark:text-slate-200">
                {submitInfo.mistakes.length > 0 ? (
                  submitInfo.mistakes.map((item) => <li key={item}>{item}</li>)
                ) : (
                  <li>No structural mistakes detected this round.</li>
                )}
              </ul>
            </div>
            <div>
              <p className="text-[11px] font-semibold tracking-wide text-indigo-600 uppercase dark:text-indigo-300">
                💡 Suggestions
              </p>
              <ul className="mt-1.5 list-inside list-disc text-sm text-slate-700 dark:text-slate-200">
                {submitInfo.suggestions.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
            <div>
              <p className="text-[11px] font-semibold tracking-wide text-violet-600 uppercase dark:text-violet-300">
                📚 Concepts to Revise
              </p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {submitInfo.concepts_to_revise.map((concept) => (
                  <span
                    key={concept}
                    className="rounded-full bg-violet-500/10 px-2.5 py-1 text-[11px] font-semibold text-violet-700 dark:text-violet-300"
                  >
                    {concept}
                  </span>
                ))}
              </div>
              <p className="mt-2 inline-flex items-center gap-1 rounded-full bg-slate-500/10 px-2.5 py-1 text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                🎯 Difficulty: {submitInfo.difficulty_rating}
              </p>
            </div>
          </div>
        </article>
      )}

      {/* Pattern Visualization — auto-detected from the problem's pattern or concept hints */}
      {submitInfo && (
        <div className="rounded-2xl border border-violet-500/25 bg-gradient-to-br from-violet-500/5 to-transparent p-4">
          <p className="mb-3 text-[11px] font-bold tracking-wider text-violet-500 uppercase dark:text-violet-400">
            🎬 Algorithm Visualization
          </p>
          <ConceptVisualizer
            hintText={`${session.problem.pattern_category} ${session.pattern_choice ?? ""} ${submitInfo.concepts_to_revise.join(" ")}`}
            compact={false}
            label="See how the pattern works step-by-step"
          />
        </div>
      )}
    </section>
  );
}
