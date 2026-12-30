import { useEffect, useState } from "react";
import { BrainCircuit, Coins, Flame, Sparkles, Target } from "lucide-react";
import type { DashboardSummaryResponse } from "../../types/dashboard";

interface KpiCardsProps {
  summary: DashboardSummaryResponse;
}

function AnimatedNumber({ value, decimals = 0 }: { value: number; decimals?: number }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    const start = performance.now();
    const duration = 650;
    const from = 0;
    let rafId = 0;

    function tick(now: number) {
      const progress = Math.min(1, (now - start) / duration);
      // Cubic ease-out for crisp SaaS counter feel
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(from + (value - from) * eased);
      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      }
    }

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [value]);

  if (decimals > 0) {
    return <>{display.toFixed(decimals)}</>;
  }
  return <>{Math.round(display).toLocaleString()}</>;
}

export function KpiCards({ summary }: KpiCardsProps) {
  const cards = [
    {
      label: "Logic Score",
      value: summary.logic_score,
      suffix: "/ 100",
      subtext: summary.is_new_user ? "Complete sessions to score" : "Across 6 DNA traits",
      icon: BrainCircuit,
      accent: "text-indigo-600 dark:text-indigo-300 bg-indigo-500/12 ring-indigo-500/20",
      glow: "from-indigo-500/15 via-transparent to-transparent",
      barColor: "bg-gradient-to-r from-indigo-500 to-violet-500",
      barPercent: Math.min(100, Math.max(0, summary.logic_score)),
    },
    {
      label: "Total XP",
      value: summary.xp,
      suffix: "pts",
      subtext: summary.xp === 0 ? "Earn XP by thinking first" : "Cumulative experience",
      icon: Sparkles,
      accent: "text-violet-600 dark:text-violet-300 bg-violet-500/12 ring-violet-500/20",
      glow: "from-violet-500/15 via-transparent to-transparent",
      barColor: "bg-gradient-to-r from-violet-500 to-fuchsia-500",
      barPercent: Math.min(100, (summary.xp % 1000) / 10),
    },
    {
      label: "Coins",
      value: summary.coins,
      suffix: "",
      subtext: "Hint & challenge currency",
      icon: Coins,
      accent: "text-amber-600 dark:text-amber-300 bg-amber-500/12 ring-amber-500/20",
      glow: "from-amber-500/15 via-transparent to-transparent",
      barColor: "bg-gradient-to-r from-amber-500 to-orange-400",
      barPercent: Math.min(100, (summary.coins / 500) * 100),
    },
    {
      label: "Current Streak",
      value: summary.current_streak,
      suffix: summary.current_streak === 1 ? "day" : "days",
      subtext: `Best: ${summary.longest_streak} ${summary.longest_streak === 1 ? "day" : "days"}`,
      icon: Flame,
      accent: "text-orange-600 dark:text-orange-300 bg-orange-500/12 ring-orange-500/20",
      glow: "from-orange-500/15 via-transparent to-transparent",
      barColor: "bg-gradient-to-r from-orange-500 to-rose-500",
      barPercent: summary.longest_streak > 0 ? Math.min(100, (summary.current_streak / summary.longest_streak) * 100) : 0,
    },
    {
      label: "Interview Readiness",
      value: summary.interview_readiness,
      suffix: "%",
      subtext: "Logic + mastery + independence",
      icon: Target,
      accent: "text-emerald-600 dark:text-emerald-300 bg-emerald-500/12 ring-emerald-500/20",
      glow: "from-emerald-500/15 via-transparent to-transparent",
      barColor: "bg-gradient-to-r from-emerald-500 to-teal-400",
      barPercent: Math.min(100, Math.max(0, summary.interview_readiness)),
    },
  ];

  return (
    <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
      {cards.map((card, idx) => {
        const Icon = card.icon;
        return (
          <article
            key={card.label}
            style={{ animationDelay: `${idx * 55}ms` }}
            className="ll-slide-up ll-hover-lift group relative overflow-hidden rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm hover:border-indigo-400/50 hover:shadow-md dark:border-white/10 dark:bg-slate-900/75 dark:shadow-none dark:hover:border-indigo-400/40"
          >
            <div
              aria-hidden="true"
              className={`pointer-events-none absolute inset-0 bg-gradient-to-br opacity-0 transition-opacity duration-300 group-hover:opacity-100 ${card.glow}`}
            />
            <div className="relative flex items-center justify-between gap-2">
              <p className="text-[11px] font-semibold tracking-wider text-slate-500 uppercase dark:text-slate-400">
                {card.label}
              </p>
              <span
                className={`inline-flex h-9 w-9 items-center justify-center rounded-xl ring-1 transition-transform duration-200 group-hover:scale-105 ${card.accent}`}
              >
                <Icon className="h-4 w-4" />
              </span>
            </div>
            <div className="relative mt-3 flex items-baseline gap-1.5">
              <span className="text-3xl font-bold tracking-tight tabular-nums text-slate-900 dark:text-white">
                <AnimatedNumber value={card.value} />
              </span>
              {card.suffix && (
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  {card.suffix}
                </span>
              )}
            </div>
            <p className="relative mt-1.5 text-xs text-slate-500 dark:text-slate-400">{card.subtext}</p>
            <div className="relative mt-3.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800/90">
              <div
                className={`ll-progress-bar h-full rounded-full ${card.barColor}`}
                style={{ width: `${card.barPercent}%` }}
              />
            </div>
          </article>
        );
      })}
    </section>
  );
}
