import { Lightbulb, Sparkles } from "lucide-react";
import type { DailyAIInsight } from "../../types/dashboard";

interface DailyInsightBannerProps {
  insight: DailyAIInsight;
}

const SOURCE_LABELS: Record<DailyAIInsight["source"], string> = {
  gemini: "AI Coach · Gemini",
  openai: "AI Coach · OpenAI",
  fallback: "Guided Insight",
};

export function DailyInsightBanner({ insight }: DailyInsightBannerProps) {
  return (
    <section className="relative overflow-hidden rounded-2xl border border-indigo-200 bg-gradient-to-br from-indigo-50 via-white to-violet-50 p-6 shadow-sm dark:border-indigo-500/30 dark:from-indigo-950/60 dark:via-slate-900/90 dark:to-violet-950/40 dark:shadow-none lg:col-span-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-600 dark:text-indigo-300">
            <Sparkles className="h-4 w-4" />
          </span>
          <h2 className="text-sm font-semibold tracking-wide text-indigo-900 uppercase dark:text-indigo-200">
            Daily AI Insight
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-indigo-300/60 bg-indigo-100/80 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-500/15 dark:text-indigo-300">
            Focus: {insight.focus_pattern}
          </span>
          <span className="rounded-full border border-slate-300/70 bg-white/80 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-300">
            {SOURCE_LABELS[insight.source]}
          </span>
        </div>
      </div>

      <p className="mt-4 text-sm leading-relaxed text-slate-700 dark:text-slate-200 sm:text-base">
        {insight.message}
      </p>

      <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-indigo-200/70 bg-white/80 p-3.5 dark:border-indigo-500/20 dark:bg-slate-950/50">
        <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-500 dark:text-amber-400" />
        <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300 sm:text-sm">
          <span className="font-semibold text-slate-800 dark:text-slate-100">Reflect: </span>
          {insight.socratic_question}
        </p>
      </div>
    </section>
  );
}
