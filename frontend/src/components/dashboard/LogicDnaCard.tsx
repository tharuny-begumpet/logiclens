import { Dna } from "lucide-react";
import type { LogicDnaResponse, PatternStatus } from "../../types/dashboard";

interface LogicDnaCardProps {
  dna: LogicDnaResponse;
}

const BAR_COLORS: Record<PatternStatus, string> = {
  strong: "bg-emerald-500 dark:bg-emerald-400",
  developing: "bg-indigo-500 dark:bg-indigo-400",
  focus: "bg-amber-500 dark:bg-amber-400",
};

export function LogicDnaCard({ dna }: LogicDnaCardProps) {
  const topPatterns = dna.pattern_profile.slice(0, 7);

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/15 text-indigo-600 dark:text-indigo-400">
            <Dna className="h-5 w-5" />
          </span>
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">Logic DNA</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Archetype:{" "}
              <span className="font-medium text-indigo-600 dark:text-indigo-300">
                {dna.dominant_archetype}
              </span>
            </p>
          </div>
        </div>
        <span className="rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-300">
          Next: {dna.next_milestone}
        </span>
      </div>

      <p className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-700 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-300 sm:text-sm">
        {dna.coaching_message}
      </p>

      {/* Horizontal pattern strength bars */}
      <div className="mt-5 space-y-3">
        {topPatterns.map((item) => (
          <div key={item.pattern}>
            <div className="mb-1 flex items-center justify-between text-xs">
              <span className="font-medium text-slate-700 dark:text-slate-200">{item.pattern}</span>
              <span className="font-mono text-slate-500 dark:text-slate-400">
                {item.mastery_percent.toFixed(0)}%
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div
                className={`h-full rounded-full transition-all duration-500 ${BAR_COLORS[item.status]}`}
                style={{ width: `${Math.max(item.mastery_percent, dna.has_data ? 2 : 0)}%` }}
              />
            </div>
          </div>
        ))}
      </div>

      {/* Cognitive trait summary */}
      <div className="mt-5 grid grid-cols-2 gap-2 border-t border-slate-100 pt-4 dark:border-slate-800 sm:grid-cols-3">
        {dna.traits.map((trait) => (
          <div
            key={trait.key}
            className="rounded-lg bg-slate-50 px-2.5 py-2 dark:bg-slate-950/60"
          >
            <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">{trait.label}</p>
            <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-white">
              {trait.score.toFixed(0)}
            </p>
          </div>
        ))}
      </div>
    </article>
  );
}
