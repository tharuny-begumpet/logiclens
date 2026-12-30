import { AlertCircle, Bug, CheckCircle2, Gauge, Loader2, ShieldAlert, Sparkles } from "lucide-react";
import type { DebugAnalyzeResponse } from "../../types/coding";

interface AnalysisPanelProps {
  analysis: DebugAnalyzeResponse | null;
  loading: boolean;
}

const SECTIONS: ReadonlyArray<{
  key: keyof Pick<
    DebugAnalyzeResponse,
    | "syntax_errors"
    | "logical_errors"
    | "runtime_errors"
    | "wrong_output_notes"
    | "edge_case_notes"
    | "practice_issues"
  >;
  label: string;
  accent: string;
}> = [
  { key: "syntax_errors", label: "Syntax", accent: "text-rose-300 border-rose-500/25 bg-rose-500/5" },
  { key: "logical_errors", label: "Logical Issues", accent: "text-amber-300 border-amber-500/25 bg-amber-500/5" },
  { key: "runtime_errors", label: "Runtime", accent: "text-orange-300 border-orange-500/25 bg-orange-500/5" },
  { key: "wrong_output_notes", label: "Output", accent: "text-sky-300 border-sky-500/25 bg-sky-500/5" },
  { key: "edge_case_notes", label: "Edge Cases", accent: "text-violet-300 border-violet-500/25 bg-violet-500/5" },
  { key: "practice_issues", label: "Best Practices", accent: "text-emerald-300 border-emerald-500/25 bg-emerald-500/5" },
];

export function AnalysisPanel({ analysis, loading }: AnalysisPanelProps) {
  if (loading) {
    return (
      <div className="space-y-3.5 bg-[#0d1117] p-4">
        <div className="flex items-center gap-2.5 rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-4 py-3 text-xs font-medium text-indigo-200">
          <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
          <span>Clearing previous analysis &amp; running fresh diagnostics…</span>
        </div>
        <div className="ll-skeleton h-16 w-full rounded-xl" />
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="ll-skeleton h-20 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="flex min-h-[260px] flex-col items-center justify-center gap-2 bg-[#0d1117] px-6 py-10 text-center">
        <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-slate-800 bg-slate-900 text-indigo-400">
          <Bug className="h-5 w-5" />
        </span>
        <p className="text-sm font-medium text-slate-300">Fresh AI Analysis Ready</p>
        <p className="max-w-xs text-xs text-slate-500">
          Click <strong className="text-slate-300">Analyze</strong> or{" "}
          <strong className="text-slate-300">Debug</strong> to inspect Syntax, Logic, Runtime,
          Output, Edge Cases, and Best Practices.
        </p>
      </div>
    );
  }

  return (
    <div className="ll-fade-in space-y-4 bg-[#0d1117] p-4 text-slate-100">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-[#161b22] px-4 py-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-indigo-400" />
          <p className="text-xs font-bold tracking-wide text-white uppercase">
            Code Analysis Report
          </p>
          <span className="rounded-full border border-indigo-500/30 bg-indigo-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-indigo-300">
            {analysis.source}
          </span>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 font-mono text-[11px] text-emerald-300">
          <Gauge className="h-3.5 w-3.5" />
          {analysis.complexity}
        </span>
      </div>

      <p className="rounded-xl border border-slate-800 bg-[#161b22]/80 p-3.5 text-xs leading-relaxed text-slate-200">
        {analysis.summary}
      </p>

      <div className="grid gap-3 sm:grid-cols-2">
        {SECTIONS.map(({ key, label, accent }) => {
          const items = analysis[key];
          const isClean = items.length === 0;
          return (
            <section
              key={key}
              className={`rounded-xl border p-3.5 ${
                isClean ? "border-slate-800 bg-[#161b22]/60" : accent
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <p className="text-[11px] font-bold tracking-wider uppercase">{label}</p>
                {isClean ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-400">
                    <CheckCircle2 className="h-3 w-3" /> Clear
                  </span>
                ) : key === "runtime_errors" || key === "syntax_errors" ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold">
                    <ShieldAlert className="h-3 w-3" /> {items.length}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold">
                    <AlertCircle className="h-3 w-3" /> {items.length}
                  </span>
                )}
              </div>
              {isClean ? (
                <p className="mt-2 text-xs text-slate-500">No issues detected.</p>
              ) : (
                <ul className="mt-2 list-inside list-disc space-y-1 text-xs text-slate-200">
                  {items.map((item, idx) => (
                    <li key={`${key}-${idx}`}>{item}</li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}
