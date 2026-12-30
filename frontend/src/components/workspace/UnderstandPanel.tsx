import { useState } from "react";
import { BookOpen, CheckCircle2, Lightbulb, Send } from "lucide-react";
import { extractApiError } from "../../api/client";
import { submitUnderstand } from "../../api/workspace";
import type {
  UnderstandResultResponse,
  WorkspaceSessionResponse,
} from "../../types/workspace";

interface UnderstandPanelProps {
  session: WorkspaceSessionResponse;
  onSessionChanged: () => void;
}

const FIELD_DEFS: ReadonlyArray<{ key: keyof UnderstandFields; label: string; hint: string }> = [
  {
    key: "input_desc",
    label: "What is the input?",
    hint: "Describe the data you receive: its type, shape, and source.",
  },
  {
    key: "output_desc",
    label: "What is the output?",
    hint: "Describe exactly what must be printed or returned.",
  },
  {
    key: "constraints_desc",
    label: "What are the constraints?",
    hint: "Note sizes, ranges, and boundary inputs (empty, single element).",
  },
  {
    key: "objective_desc",
    label: "What is the objective?",
    hint: "State the goal in one sentence before any approach.",
  },
];

interface UnderstandFields {
  input_desc: string;
  output_desc: string;
  constraints_desc: string;
  objective_desc: string;
}

export function UnderstandPanel({ session, onSessionChanged }: UnderstandPanelProps) {
  const [fields, setFields] = useState<UnderstandFields>({
    input_desc: "",
    output_desc: "",
    constraints_desc: "",
    objective_desc: "",
  });
  const [result, setResult] = useState<UnderstandResultResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit() {
    setError(null);
    setBusy(true);
    try {
      setResult(
        await submitUnderstand(session.problem.id, fields)
      );
      onSessionChanged();
    } catch (err) {
      setError(extractApiError(err, "Failed to submit your understanding."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex items-center gap-2">
        <BookOpen className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Stage 1 — Understand the Problem
        </h2>
      </div>
      <p className="text-sm text-slate-600 dark:text-slate-300">
        Before any approach or code, prove you understand the problem: its input, output,
        constraints, and objective.
      </p>

      <div className="grid gap-4 sm:grid-cols-2">
        {FIELD_DEFS.map(({ key, label, hint }) => (
          <label
            key={key}
            className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400"
          >
            {label}
            <textarea
              value={fields[key]}
              onChange={(event) =>
                setFields((current) => ({ ...current, [key]: event.target.value }))
              }
              rows={3}
              placeholder={hint}
              className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            />
          </label>
        ))}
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
        {busy ? "Checking..." : "Submit Understanding"}
      </button>

      {result && (
        <article
          className={`space-y-2 rounded-xl border p-4 ${
            result.passed
              ? "border-emerald-500/30 bg-emerald-500/5"
              : "border-amber-500/30 bg-amber-500/5"
          }`}
        >
          <p className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            {result.passed ? (
              <>
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                Understanding confirmed — Approach stage unlocked
              </>
            ) : (
              <>
                <Lightbulb className="h-4 w-4 text-amber-500" />
                Not yet — strengthen your understanding
              </>
            )}
          </p>
          <p className="text-sm text-slate-700 dark:text-slate-200">{result.message}</p>
          {result.correction && (
            <div className="space-y-1 text-sm">
              {result.correction.what_wrong && (
                <p className="text-slate-700 dark:text-slate-200">
                  <span className="font-semibold">What's wrong:</span> {result.correction.what_wrong}
                </p>
              )}
              {result.correction.why_wrong && (
                <p className="text-slate-600 dark:text-slate-300">
                  <span className="font-semibold">Why:</span> {result.correction.why_wrong}
                </p>
              )}
              {result.correction.how_to_correct && (
                <p className="text-indigo-700 dark:text-indigo-300">
                  <span className="font-semibold">How to correct:</span> {result.correction.how_to_correct}
                </p>
              )}
            </div>
          )}
        </article>
      )}
    </section>
  );
}
