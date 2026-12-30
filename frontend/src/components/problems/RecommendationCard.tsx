import { Sparkles, Target } from "lucide-react";
import { Link } from "react-router-dom";
import type { RecommendationResponse } from "../../types/problems";

interface RecommendationCardProps {
  recommendation: RecommendationResponse;
}

const DIFFICULTY_STYLES: Record<string, string> = {
  easy: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  medium: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  hard: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

export function RecommendationCard({ recommendation }: RecommendationCardProps) {
  const problem = recommendation.next_problem;

  return (
    <article className="rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-500/10 to-white p-6 shadow-sm dark:to-slate-900/80 dark:shadow-none">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            AI Recommendation
          </h2>
        </div>
        <span className="rounded-full bg-slate-900/5 px-2.5 py-1 text-[11px] font-semibold tracking-wide text-slate-600 uppercase dark:bg-white/10 dark:text-slate-300">
          {recommendation.source}
        </span>
      </div>

      <dl className="mt-4 grid gap-3 sm:grid-cols-2">
        <div>
          <dt className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            Next Problem
          </dt>
          <dd className="mt-1 text-sm font-medium text-slate-900 dark:text-white">
            {problem ? problem.title : "No unlocked problems yet"}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            Next Topic / Pattern
          </dt>
          <dd className="mt-1 text-sm text-slate-700 dark:text-slate-200">
            {recommendation.next_topic} · {recommendation.next_pattern}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            Recommended Difficulty
          </dt>
          <dd className="mt-1">
            <span
              className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                DIFFICULTY_STYLES[recommendation.recommended_difficulty] ?? DIFFICULTY_STYLES.medium
              }`}
            >
              {recommendation.recommended_difficulty}
            </span>
          </dd>
        </div>
        <div>
          <dt className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            Why this
          </dt>
          <dd className="mt-1 text-sm text-slate-700 dark:text-slate-200">
            {recommendation.reason}
          </dd>
        </div>
      </dl>

      <div className="mt-4 rounded-xl border border-slate-200 bg-white/70 p-4 dark:border-slate-700 dark:bg-slate-900/60">
        <p className="flex items-center gap-2 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          <Target className="h-3.5 w-3.5" />
          Mock Interview Prompt
        </p>
        <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">
          {recommendation.mock_interview_prompt}
        </p>
      </div>

      {problem && (
        <Link
          to={`/workspace/${problem.id}`}
          className="mt-4 inline-flex items-center justify-center rounded-lg bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-400"
        >
          Start LogicLens
        </Link>
      )}
    </article>
  );
}
