import { AlertCircle, BookOpen, CheckCircle2, History, PlayCircle } from "lucide-react";
import type { RecentActivityItem } from "../../types/dashboard";

interface TopicsAndActivityProps {
  strongTopics: string[];
  weakTopics: string[];
  recentActivity: RecentActivityItem[];
}

function formatRelativeDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function TopicsAndActivity({
  strongTopics,
  weakTopics,
  recentActivity,
}: TopicsAndActivityProps) {
  return (
    <section className="grid gap-6 lg:grid-cols-2">
      {/* Strong & Weak Topics */}
      <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Strengths &amp; Focus Areas
        </h2>
        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
          Derived from your Learning Memory and pattern performance.
        </p>

        <div className="mt-5 space-y-5">
          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold tracking-wide text-emerald-700 uppercase dark:text-emerald-400">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>Strong Topics</span>
            </div>
            {strongTopics.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {strongTopics.map((topic) => (
                  <span
                    key={topic}
                    className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-700 dark:text-emerald-300"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                No strong topics recorded yet. Solve your first sessions to unlock strengths.
              </p>
            )}
          </div>

          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold tracking-wide text-amber-700 uppercase dark:text-amber-400">
              <AlertCircle className="h-3.5 w-3.5" />
              <span>Focus / Weak Topics</span>
            </div>
            {weakTopics.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {weakTopics.map((topic) => (
                  <span
                    key={topic}
                    className="rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-700 dark:text-amber-300"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                No focus areas flagged yet. As you practice, patterns needing attention will appear
                here.
              </p>
            )}
          </div>
        </div>
      </article>

      {/* Recent Activity Feed */}
      <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Recent Activity
            </h2>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Latest reasoning replays and Logic Journal reflections.
            </p>
          </div>
          <History className="h-4 w-4 text-slate-400" />
        </div>

        {recentActivity.length > 0 ? (
          <ul className="mt-4 divide-y divide-slate-100 dark:divide-slate-800/80">
            {recentActivity.map((item) => (
              <li key={item.id} className="flex items-start justify-between gap-3 py-3">
                <div className="flex items-start gap-3">
                  <span
                    className={`mt-0.5 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                      item.activity_type === "replay"
                        ? "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400"
                        : "bg-violet-500/10 text-violet-600 dark:text-violet-400"
                    }`}
                  >
                    {item.activity_type === "replay" ? (
                      <PlayCircle className="h-4 w-4" />
                    ) : (
                      <BookOpen className="h-4 w-4" />
                    )}
                  </span>
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
                      {item.title}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {item.subtitle}
                      {item.pattern_category ? ` · ${item.pattern_category}` : ""}
                    </p>
                  </div>
                </div>
                <span className="shrink-0 text-xs text-slate-400 dark:text-slate-500">
                  {formatRelativeDate(item.timestamp)}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <div className="mt-5 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center dark:border-slate-700 dark:bg-slate-950/50">
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
              No activity yet
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Your reasoning replays and journal entries will show up here as soon as you begin
              solving.
            </p>
          </div>
        )}
      </article>
    </section>
  );
}
