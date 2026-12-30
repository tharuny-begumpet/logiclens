import { useState } from "react";
import { EyeOff, Send } from "lucide-react";
import { extractApiError } from "../../api/client";
import { submitStage1 } from "../../api/workspace";
import {
  APPROACH_OPTIONS,
  DATA_STRUCTURE_OPTIONS,
  type SocraticFeedbackResponse,
  type WorkspaceSessionResponse,
} from "../../types/workspace";
import { PATTERN_OPTIONS } from "../../types/problems";

interface Stage1PanelProps {
  session: WorkspaceSessionResponse;
  onSessionChanged: () => void;
}

const selectClass =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200";

export function Stage1Panel({ session, onSessionChanged }: Stage1PanelProps) {
  const [pattern, setPattern] = useState(session.pattern_choice ?? "");
  const [dataStructure, setDataStructure] = useState(session.data_structure_choice ?? "");
  const [approach, setApproach] = useState(session.approach_choice ?? "");
  const [feedback, setFeedback] = useState<SocraticFeedbackResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit() {
    if (!pattern || !dataStructure || !approach) {
      setError("Choose a pattern, data structure, and approach before submitting.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      setFeedback(
        await submitStage1(session.problem.id, {
          pattern,
          data_structure: dataStructure,
          approach,
        })
      );
      onSessionChanged();
    } catch (err) {
      setError(extractApiError(err, "Failed to submit Stage 1."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex items-center gap-2">
        <EyeOff className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Stage 1 — Pattern Recognition
        </h2>
      </div>
      <p className="text-sm text-slate-600 dark:text-slate-300">
        The code editor stays hidden. Identify the underlying pattern and structure before any
        syntax touches your thinking.
      </p>

      <div className="grid gap-4 sm:grid-cols-3">
        <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          Pattern
          <select value={pattern} onChange={(event) => setPattern(event.target.value)} className={selectClass}>
            <option value="">Select pattern</option>
            {PATTERN_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          Data Structure
          <select
            value={dataStructure}
            onChange={(event) => setDataStructure(event.target.value)}
            className={selectClass}
          >
            <option value="">Select structure</option>
            {DATA_STRUCTURE_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          Approach
          <select value={approach} onChange={(event) => setApproach(event.target.value)} className={selectClass}>
            <option value="">Select approach</option>
            {APPROACH_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-rose-500/10 px-3 py-2 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </p>
      )}

      <button
        type="button"
        onClick={() => void handleSubmit()}
        disabled={busy}
        className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
      >
        <Send className="h-4 w-4" />
        {busy ? "Submitting..." : "Submit Stage 1"}
      </button>

      {feedback && (
        <article className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-4">
          <p className="text-[11px] font-semibold tracking-wide text-indigo-600 uppercase dark:text-indigo-300">
            {feedback.persona} · {feedback.source}
          </p>
          <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">{feedback.message}</p>
          <p className="mt-2 text-sm font-medium text-slate-900 dark:text-white">
            {feedback.question}
          </p>
        </article>
      )}
    </section>
  );
}
