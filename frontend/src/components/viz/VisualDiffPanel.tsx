import { AlertTriangle, ArrowRight, CheckCircle2, Lightbulb, XCircle } from "lucide-react";
import type { ExecutionCaseResult } from "../../types/workspace";

interface VisualDiffPanelProps {
  failedCases: ExecutionCaseResult[];
  hint?: string;
}

/**
 * Replaces plain "Wrong Answer" messages with a side-by-side visual diff of
 * the user's execution output vs. expected output, highlighting the exact
 * divergence index and showing a Socratic hint.
 */
export function VisualDiffPanel({ failedCases, hint }: VisualDiffPanelProps) {
  if (failedCases.length === 0) return null;

  return (
    <section className="ll-slide-up space-y-3 rounded-2xl border border-rose-500/35 bg-[#130d12] p-4 text-slate-100">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 text-xs font-bold tracking-wide text-rose-300 uppercase">
          <AlertTriangle className="h-4 w-4" />
          Visual Output Comparison — Logic Divergence Detected
        </p>
        <span className="rounded-full bg-rose-500/15 px-2.5 py-0.5 text-[10px] font-semibold text-rose-300">
          {failedCases.length} failing case(s)
        </span>
      </header>

      <div className="space-y-3">
        {failedCases.slice(0, 3).map((tc) => {
          const expected = (tc.expected_output ?? "").trim();
          const actual = (tc.actual_output ?? "").trim();
          const maxLen = Math.max(expected.length, actual.length, 1);
          let diffIndex = -1;
          for (let i = 0; i < maxLen; i++) {
            if (expected[i] !== actual[i]) {
              diffIndex = i;
              break;
            }
          }

          return (
            <div key={tc.index} className="rounded-xl border border-slate-800 bg-[#0b0e14] p-3.5">
              <div className="mb-2 flex items-center justify-between text-[11px]">
                <span className="font-mono text-slate-400">
                  Case #{tc.index + 1} · stdin:{" "}
                  <span className="text-slate-200">{tc.input || "(empty)"}</span>
                </span>
                {diffIndex >= 0 && (
                  <span className="rounded bg-amber-500/15 px-2 py-0.5 font-mono text-[10px] text-amber-300">
                    diverges at char {diffIndex + 1}
                  </span>
                )}
              </div>

              <div className="grid items-stretch gap-3 sm:grid-cols-[1fr_auto_1fr]">
                {/* User output */}
                <div className="rounded-lg border border-rose-500/30 bg-rose-500/5 p-2.5">
                  <p className="mb-1 flex items-center gap-1 text-[10px] font-bold text-rose-300 uppercase">
                    <XCircle className="h-3 w-3" /> Your Output
                  </p>
                  <pre className="whitespace-pre-wrap break-all font-mono text-xs text-rose-200">
                    {actual ? (
                      actual.split("").map((ch, i) => (
                        <span
                          key={i}
                          className={
                            i === diffIndex
                              ? "rounded bg-rose-500/45 px-0.5 font-bold text-white ring-1 ring-rose-400"
                              : undefined
                          }
                        >
                          {ch}
                        </span>
                      ))
                    ) : (
                      <span className="text-slate-500">(empty)</span>
                    )}
                  </pre>
                </div>

                <div className="hidden items-center justify-center text-slate-600 sm:flex">
                  <ArrowRight className="h-4 w-4" />
                </div>

                {/* Expected output */}
                <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-2.5">
                  <p className="mb-1 flex items-center gap-1 text-[10px] font-bold text-emerald-300 uppercase">
                    <CheckCircle2 className="h-3 w-3" /> Expected Output
                  </p>
                  <pre className="whitespace-pre-wrap break-all font-mono text-xs text-emerald-200">
                    {expected ? (
                      expected.split("").map((ch, i) => (
                        <span
                          key={i}
                          className={
                            i === diffIndex
                              ? "rounded bg-emerald-500/45 px-0.5 font-bold text-white ring-1 ring-emerald-400"
                              : undefined
                          }
                        >
                          {ch}
                        </span>
                      ))
                    ) : (
                      <span className="text-slate-500">(none)</span>
                    )}
                  </pre>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <p className="flex items-start gap-2 rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-3 py-2 text-xs text-indigo-200">
        <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <span>
          {hint ??
            "Switch to the Visualizer tab to step through your variables and pinpoint the exact line where your state diverged from the expected behavior."}
        </span>
      </p>
    </section>
  );
}
