import { CalendarCheck2, Clock, Layers } from "lucide-react";
import type { DailyChallengeCard as DailyChallengeType } from "../../types/dashboard";

interface DailyChallengeCardProps {
  challenge: DailyChallengeType | null;
}

const DIFFICULTY_STYLES: Record<string, string> = {
  easy: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  medium: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  hard: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
};

export function DailyChallengeCard({ challenge }: DailyChallengeCardProps) {
  return (
    <section className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div>
        <div className="flex items-center gap-2">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
            <CalendarCheck2 className="h-4 w-4" />
          </span>
          <h2 className="text-sm font-semibold tracking-wide text-slate-700 uppercase dark:text-slate-200">
            Daily Challenge
          </h2>
        </div>

        {challenge ? (
          <div className="mt-4">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${
                  DIFFICULTY_STYLES[challenge.difficulty] ?? DIFFICULTY_STYLES.medium
                }`}
              >
                {challenge.difficulty}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
                <Layers className="h-3 w-3" />
                {challenge.pattern_category}
              </span>
            </div>
            <h3 className="mt-3 text-lg font-bold text-slate-900 dark:text-white">
              {challenge.title}
            </h3>
            <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
              Start by naming the core pattern before sketching your algorithm steps.
            </p>
          </div>
        ) : (
          <div className="mt-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-950/50">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-600 dark:text-slate-300">
              <Clock className="h-4 w-4 text-indigo-500 dark:text-indigo-400" />
              <span>Coming soon</span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
              Daily challenges activate automatically once problems are published in the Problem
              Library module.
            </p>
          </div>
        )}
      </div>

      <p className="mt-4 text-xs text-slate-400 dark:text-slate-500">
        {challenge
          ? "Workspace launch arrives in an upcoming module."
          : "Use today to reflect on the Socratic prompt beside you."}
      </p>
    </section>
  );
}
