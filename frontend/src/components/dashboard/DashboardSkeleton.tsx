export function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, idx) => (
          <div
            key={idx}
            className="h-28 rounded-2xl border border-slate-200 bg-white/80 p-5 dark:border-slate-800 dark:bg-slate-900/70"
          >
            <div className="h-3 w-20 rounded bg-slate-200 dark:bg-slate-800" />
            <div className="mt-4 h-7 w-16 rounded bg-slate-200 dark:bg-slate-800" />
            <div className="mt-3 h-2.5 w-24 rounded bg-slate-200 dark:bg-slate-800" />
          </div>
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="h-44 rounded-2xl border border-slate-200 bg-white/80 dark:border-slate-800 dark:bg-slate-900/70 lg:col-span-2" />
        <div className="h-44 rounded-2xl border border-slate-200 bg-white/80 dark:border-slate-800 dark:bg-slate-900/70" />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="h-80 rounded-2xl border border-slate-200 bg-white/80 dark:border-slate-800 dark:bg-slate-900/70" />
        <div className="h-80 rounded-2xl border border-slate-200 bg-white/80 dark:border-slate-800 dark:bg-slate-900/70" />
      </div>
      <div className="h-80 rounded-2xl border border-slate-200 bg-white/80 dark:border-slate-800 dark:bg-slate-900/70" />
    </div>
  );
}
