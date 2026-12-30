import { useState } from "react";
import { Brain, ShieldCheck, ShieldX } from "lucide-react";
import { extractApiError } from "../../api/client";
import { submitExplain } from "../../api/workspace";
import type { ExplainScorecardResponse, WorkspaceSessionResponse } from "../../types/workspace";

interface ExplainGateProps {
  session: WorkspaceSessionResponse;
  onSessionChanged: () => void;
}

function ScoreBar({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
        <span>{label}</span>
        <span className="font-semibold">{value.toFixed(1)}%</span>
      </div>
      <div className="mt-1 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-indigo-500"
          style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
        />
      </div>
    </div>
  );
}

export function ExplainGate({ session, onSessionChanged }: ExplainGateProps) {
  const [text, setText] = useState(session.explanation_text ?? "");
  const [scorecard, setScorecard] = useState<ExplainScorecardResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit() {
    if (text.trim().length < 20) {
      setError("Write at least a couple of sentences explaining your reasoning.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      setScorecard(await submitExplain(session.problem.id, { explanation_text: text }));
      onSessionChanged();
    } catch (err) {
      setError(extractApiError(err, "Failed to score your explanation."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex items-center gap-2">
        <Brain className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Explain My Thinking
        </h2>
      </div>
      <p className="text-sm text-slate-600 dark:text-slate-300">
        Argue your approach before code: the pattern, the traversal, and at least one edge case.
        Passing this gate unlocks the Algorithm Builder.
      </p>

      <textarea
        value={text}
        onChange={(event) => setText(event.target.value)}
        rows={6}
        placeholder="I plan to use ... because ... I will handle the empty input by ..."
        className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
      />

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
        {busy ? "Scoring..." : "Submit Explanation"}
      </button>

      {scorecard && (
        <article className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-900/60">
          <p className="flex items-center gap-2 text-sm font-semibold">
            {scorecard.passed ? (
              <>
                <ShieldCheck className="h-4 w-4 text-emerald-500" />
                <span className="text-emerald-600 dark:text-emerald-300">
                  Gate passed — Stage 2 unlocked
                </span>
              </>
            ) : (
              <>
                <ShieldX className="h-4 w-4 text-rose-500" />
                <span className="text-rose-600 dark:text-rose-300">
                  Not yet — strengthen your reasoning and resubmit
                </span>
              </>
            )}
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <ScoreBar label="Logic Quality" value={scorecard.logic_quality} />
            <ScoreBar label="Completeness" value={scorecard.completeness} />
            <ScoreBar label="Missing Edge Cases" value={scorecard.missing_edge_cases} />
            <ScoreBar label="Confidence" value={scorecard.confidence} />
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-200">{scorecard.feedback}</p>
        </article>
      )}
    </section>
  );
}
