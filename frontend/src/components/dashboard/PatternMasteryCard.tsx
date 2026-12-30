import { useState } from "react";
import { BarChart3, Radar as RadarIcon } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTheme } from "../../context/ThemeContext";
import type { PatternMasteryResponse } from "../../types/dashboard";

interface PatternMasteryCardProps {
  mastery: PatternMasteryResponse;
}

export function PatternMasteryCard({ mastery }: PatternMasteryCardProps) {
  const [chartMode, setChartMode] = useState<"bar" | "radar">("bar");
  const { isDark } = useTheme();

  const chartData = mastery.patterns.map((p) => ({
    pattern: p.pattern,
    shortName:
      p.pattern === "Dynamic Programming"
        ? "DP"
        : p.pattern === "Sliding Window"
          ? "Window"
          : p.pattern === "Linked Lists"
            ? "Lists"
            : p.pattern,
    mastery: p.mastery_percent,
  }));

  const gridColor = isDark ? "#1e293b" : "#e2e8f0";
  const tickColor = isDark ? "#94a3b8" : "#475569";
  const tooltipStyle = {
    backgroundColor: isDark ? "#0f172a" : "#ffffff",
    borderColor: isDark ? "#334155" : "#cbd5e1",
    color: isDark ? "#f8fafc" : "#0f172a",
    borderRadius: "0.75rem",
    fontSize: "12px",
  };

  return (
    <article className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Pattern Mastery ({mastery.total_patterns} Core Patterns)
          </h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Average mastery:{" "}
            <span className="font-semibold text-slate-700 dark:text-slate-200">
              {mastery.average_mastery.toFixed(1)}%
            </span>
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => setChartMode("bar")}
            className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium transition ${
              chartMode === "bar"
                ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-300"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
            }`}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            Bar
          </button>
          <button
            type="button"
            onClick={() => setChartMode("radar")}
            className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium transition ${
              chartMode === "radar"
                ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-300"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
            }`}
          >
            <RadarIcon className="h-3.5 w-3.5" />
            Radar
          </button>
        </div>
      </div>

      <div className="mt-5 h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {chartMode === "bar" ? (
            <BarChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 24 }}>
              <CartesianGrid stroke={gridColor} strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="shortName"
                tick={{ fill: tickColor, fontSize: 10 }}
                interval={0}
                angle={-30}
                textAnchor="end"
              />
              <YAxis domain={[0, 100]} tick={{ fill: tickColor, fontSize: 11 }} />
              <Tooltip
                contentStyle={tooltipStyle}
                formatter={(value: number) => [`${value}%`, "Mastery"]}
                labelFormatter={(_label, payload) =>
                  (payload?.[0]?.payload as { pattern?: string } | undefined)?.pattern ?? ""
                }
              />
              <Bar dataKey="mastery" fill="#6366f1" radius={[6, 6, 0, 0]} maxBarSize={28} />
            </BarChart>
          ) : (
            <RadarChart data={chartData} outerRadius="72%">
              <PolarGrid stroke={gridColor} />
              <PolarAngleAxis dataKey="shortName" tick={{ fill: tickColor, fontSize: 10 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={{ fill: tickColor, fontSize: 9 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Radar
                name="Mastery %"
                dataKey="mastery"
                stroke="#6366f1"
                fill="#6366f1"
                fillOpacity={0.35}
              />
            </RadarChart>
          )}
        </ResponsiveContainer>
      </div>

      {!mastery.has_data && (
        <p className="mt-2 text-center text-xs text-slate-500 dark:text-slate-400">
          All 12 core patterns start at 0%. Mastery updates automatically as you complete problems
          and reflections.
        </p>
      )}
    </article>
  );
}
