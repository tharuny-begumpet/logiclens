import { useState } from "react";
import { AlertTriangle, Lightbulb } from "lucide-react";
import { revealSolution } from "../../api/coding";
import type { SolutionRevealResponse } from "../../types/coding";

interface RevealSolutionProps {
  problemId: number;
  hasSolution: boolean;
}

export function RevealSolution({ problemId, hasSolution }: RevealSolutionProps) {
  const [confirming, setConfirming] = useState(false);
  const [solution, setSolution] = useState<SolutionRevealResponse | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleReveal() {
    setBusy(true);
    try {
      setSolution(await revealSolution(problemId));
      setConfirming(false);
    } catch {
      setSolution(null);
    } finally {
      setBusy(false);
    }
  }

  if (!hasSolution) {
    return null;
  }

  return (
    <div className="space-y-2">
      {solution ? (
        <article className="space-y-2 rounded-xl border border-amber-500/30 bg-amber-500/5 p-3">
          <p className="text-[11px] font-semibold text-amber-700 uppercase dark:text-amber-300">
            Reference solution
          </p>
          <pre className="overflow-x-auto rounded-lg bg-slate-950 p-2 text-xs text-slate-100">
            {solution.solution_code}
          </pre>
          <div className="flex flex-wrap gap-1.5">
            {solution.tags.map((tag) => (
              <span
                key={tag}
                className="rounded-full bg-slate-500/10 px-2 py-0.5 text-[10px] font-semibold text-slate-600 dark:text-slate-300"
              >
                {tag}
              </span>
            ))}
          </div>
        </article>
      ) : confirming ? (
        <div className="space-y-2 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3">
          <p className="flex items-center gap-1.5 text-xs font-semibold text-amber-800 dark:text-amber-200">
            <AlertTriangle className="h-3.5 w-3.5" />
            Reveal the reference solution?
          </p>
          <p className="text-[11px] text-slate-600 dark:text-slate-300">
            Try hint levels 1–5 first — the insight sticks better when the solution arrives last.
            Reveal anyway?
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => void handleReveal()}
              disabled={busy}
              className="rounded-lg bg-amber-500 px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-amber-400 disabled:opacity-50"
            >
              {busy ? "Revealing..." : "Yes, reveal solution"}
            </button>
            <button
              type="button"
              onClick={() => setConfirming(false)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-[11px] font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-300"
            >
              Keep trying
            </button>
          </div>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setConfirming(true)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-[11px] font-semibold text-amber-700 transition hover:bg-amber-500/20 dark:text-amber-300"
        >
          <Lightbulb className="h-3.5 w-3.5" />
          Reveal Solution
        </button>
      )}
    </div>
  );
}
