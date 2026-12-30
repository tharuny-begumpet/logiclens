import { useState } from "react";
import { TrendingUp } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTheme } from "../../context/ThemeContext";
import type { DashboardProgressResponse, ProgressRange } from "../../types/dashboard";

interface ProgressChartsCardProps {
  progress: DashboardProgressResponse | null;
  range: ProgressRange;
  loading: boolean;
  onRangeChange: (nextRange: ProgressRange) => void;
}

type MetricKey =
  | "logic_score"
  | "confidence_score"
  | "thinking_speed_score"
  | "hint_dependency_score"
  | "interview_readiness";

const METRICS: ReadonlyArray<{
  key: MetricKey;
  label: string;
  color: string;
  invertDelta?: boolean;
}> = [
  { key: "logic_score", label: "Logic Score Growth", color: "#6366f1" },
  { key: "confidence_score", label: "Confidence Growth", color: "#10b981" },
  { key: "thinking_speed_score", label: "Thinking Speed", color: "#0ea5e9" },
  { key: "hint_dependency_score", label: "Hint Dependency", color: "#f59e0b", invertDelta: true },
  { key: "interview_readiness", label: "Interview Readiness", color: "#8b5cf6" },
];

const RANGES: ReadonlyArray<ProgressRange> = ["7d", "30d", "90d"];

function formatDateTick(dateStr: string): string {
  const parsed = new Date(`${dateStr}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateStr;
  return parsed.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function ProgressChartsCard({
  progress,
  range,
  loading,
  onRangeChange,
}: ProgressChartsCardProps) {
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>("logic_score");
  const { isDark } = useTheme();

  const activeMetric = METRICS.find((m) => m.key === selectedMetric) ?? METRICS[0];
  const gridColor = isDark ? "#1e293b" : "#e2e8f0";
  const tickColor = isDark ? "#94a3b8" : "#475569";
  const tooltipStyle = {
    backgroundColor: isDark ? "#0f172a" : "#ffffff",
    borderColor: isDark ? "#334155" : "#cbd5e1",
    color: isDark ? "#f8fafc" : "#0f172a",
    borderRadius: "0.75rem",
    fontSize: "12px",
  };

  const deltaValue = progress?.deltas[selectedMetric] ?? 0;
  const isPositiveOutcome = activeMetric.invertDelta ? deltaValue < 0 : deltaValue > 0;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/15 text-indigo-600 dark:text-indigo-400">
            <TrendingUp className="h-5 w-5" />
          </span>
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Daily Logic Progress
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Track cognitive growth and independence over time.
            </p>
          </div>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
          {RANGES.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => onRangeChange(item)}
              className={`rounded-md px-3 py-1 text-xs font-semibold uppercase transition ${
                range === item
                  ? "bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-300"
                  : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      {/* Metric selector pills */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {METRICS.map((metric) => (
            <button
              key={metric.key}
              type="button"
              onClick={() => setSelectedMetric(metric.key)}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                selectedMetric === metric.key
                  ? "border-indigo-500/50 bg-indigo-500/15 text-indigo-700 dark:text-indigo-300"
                  : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              {metric.label}
            </button>
          ))}
        </div>

        {progress?.has_data && progress.series.length >= 2 && (
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              deltaValue === 0
                ? "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                : isPositiveOutcome
                  ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                  : "bg-amber-500/10 text-amber-700 dark:text-amber-300"
            }`}
          >
            {deltaValue > 0 ? `+${deltaValue}` : deltaValue} pts over {range}
          </span>
        )}
      </div>

      <div className="mt-5">
        {loading ? (
          <div className="h-72 animate-pulse rounded-xl bg-slate-100 dark:bg-slate-800/60" />
        ) : progress?.has_data ? (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="h-72 lg:col-span-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={progress.series}
                  margin={{ top: 10, right: 12, left: -16, bottom: 4 }}
                >
                  <defs>
                    <linearGradient id="logicProgressFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={activeMetric.color} stopOpacity={0.32} />
                      <stop offset="95%" stopColor={activeMetric.color} stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={gridColor} strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tickFormatter={formatDateTick}
                    tick={{ fill: tickColor, fontSize: 11 }}
                  />
                  <YAxis domain={[0, 100]} tick={{ fill: tickColor, fontSize: 11 }} />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    labelFormatter={(label) => formatDateTick(String(label))}
                    formatter={(value: number) => [`${value}`, activeMetric.label]}
                  />
                  <Area
                    type="monotone"
                    dataKey={activeMetric.key}
                    stroke={activeMetric.color}
                    strokeWidth={2.5}
                    fill="url(#logicProgressFill)"
                    activeDot={{ r: 5 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <div className="h-72">
              <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
                Readiness vs. Hint Dependency
              </p>
              <ResponsiveContainer width="100%" height="90%">
                <LineChart
                  data={progress.series}
                  margin={{ top: 6, right: 8, left: -20, bottom: 4 }}
                >
                  <CartesianGrid stroke={gridColor} strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tickFormatter={formatDateTick}
                    tick={{ fill: tickColor, fontSize: 10 }}
                  />
                  <YAxis domain={[0, 100]} tick={{ fill: tickColor, fontSize: 10 }} />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    labelFormatter={(label) => formatDateTick(String(label))}
                  />
                  <Line
                    type="monotone"
                    dataKey="interview_readiness"
                    name="Readiness"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="hint_dependency_score"
                    name="Hint Dependency"
                    stroke="#f59e0b"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        ) : (
          <div className="flex h-60 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 text-center dark:border-slate-700 dark:bg-slate-950/50">
            <TrendingUp className="h-8 w-8 text-slate-400 dark:text-slate-500" />
            <p className="mt-3 text-sm font-medium text-slate-700 dark:text-slate-200">
              No progress snapshots for the last {range}
            </p>
            <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
              Daily Logic Score, Confidence, Thinking Speed, Hint Dependency, and Interview
              Readiness trends will appear here once you complete practice sessions.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
