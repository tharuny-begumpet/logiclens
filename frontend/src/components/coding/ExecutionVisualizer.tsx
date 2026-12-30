import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  Layers,
  Loader2,
  Pause,
  Play,
  RotateCcw,
  Terminal,
  Variable,
  Zap,
} from "lucide-react";
import type { DebugVisualizeResponse, TraceStep } from "../../types/coding";
import { ERROR_TYPE_GUIDANCE } from "../../types/coding";

interface ExecutionVisualizerProps {
  trace: DebugVisualizeResponse | null;
  loading: boolean;
  highlightedLine?: number | null;
}

const EVENT_COLORS: Record<string, string> = {
  call: "border-sky-500/40 bg-sky-500/15 text-sky-300",
  line: "border-indigo-500/35 bg-indigo-500/15 text-indigo-300",
  return: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
  exception: "border-rose-500/45 bg-rose-500/15 text-rose-300",
};

export function ExecutionVisualizer({
  trace,
  loading,
  highlightedLine,
}: ExecutionVisualizerProps) {
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(800);
  const timerRef = useRef<number | null>(null);

  const steps: TraceStep[] = trace?.steps ?? [];

  useEffect(() => {
    setIndex(0);
    setPlaying(false);
  }, [trace]);

  useEffect(() => {
    if (!playing || steps.length === 0) return;
    timerRef.current = window.setInterval(() => {
      setIndex((current) => {
        if (current >= steps.length - 1) {
          setPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, speedMs);
    return () => {
      if (timerRef.current !== null) window.clearInterval(timerRef.current);
    };
  }, [playing, speedMs, steps.length]);

  const current: TraceStep | null = useMemo(
    () => (steps.length > 0 ? steps[Math.min(index, steps.length - 1)] : null),
    [index, steps]
  );

  const previousLocals = useMemo<Record<string, string>>(
    () => (index > 0 && steps[index - 1] ? steps[index - 1].locals ?? {} : {}),
    [index, steps]
  );

  const cumulativeOutput = useMemo(() => {
    if (!current) return trace?.stdout ?? "";
    return steps
      .slice(0, index + 1)
      .map((step) => step.output_delta ?? "")
      .filter(Boolean)
      .join("\n");
  }, [current, index, steps, trace]);

  const timelineSlice = useMemo(() => {
    if (steps.length <= 24) return steps.map((s, i) => ({ s, i }));
    const start = Math.max(0, index - 10);
    const end = Math.min(steps.length, start + 24);
    return steps.slice(start, end).map((s, offset) => ({ s, i: start + offset }));
  }, [steps, index]);

  if (loading) {
    return (
      <div className="flex min-h-[260px] flex-col items-center justify-center gap-3 bg-[#0d1117] p-6">
        <Loader2 className="h-6 w-6 animate-spin text-violet-400" />
        <p className="text-xs font-medium text-slate-300">
          Capturing fresh execution trace…
        </p>
        <div className="mt-2 w-full max-w-md space-y-2">
          <div className="ll-skeleton h-3 w-4/5 rounded" />
          <div className="ll-skeleton h-3 w-3/5 rounded" />
          <div className="ll-skeleton h-12 w-full rounded-xl" />
        </div>
      </div>
    );
  }

  if (!trace) {
    return (
      <div className="flex min-h-[260px] flex-col items-center justify-center gap-2 bg-[#0d1117] px-6 py-10 text-center">
        <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-slate-800 bg-slate-900 text-violet-400">
          <Zap className="h-5 w-5" />
        </span>
        <p className="text-sm font-medium text-slate-300">Execution Visualizer Ready</p>
        <p className="max-w-xs text-xs text-slate-500">
          Run your code or click <strong className="text-slate-300">Visualize</strong> to inspect
          variables, loops, functions, recursion, and stack frames step by step.
        </p>
      </div>
    );
  }

  return (
    <div className="ll-fade-in flex h-full min-h-0 flex-col gap-3.5 overflow-auto bg-[#0d1117] p-4 text-slate-100">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${
            trace.engine === "pyodide"
              ? "border-emerald-500/35 bg-emerald-500/15 text-emerald-300"
              : "border-amber-500/35 bg-amber-500/15 text-amber-300"
          }`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${trace.engine === "pyodide" ? "bg-emerald-400" : "bg-amber-400"}`} />
          {trace.engine === "pyodide" ? "Pyodide Live Trace" : "Simulated Trace"}
        </span>
        <label className="flex items-center gap-2 text-[10px] text-slate-400">
          Speed
          <input
            type="range"
            min={150}
            max={2000}
            step={50}
            value={2200 - speedMs}
            onChange={(event) => setSpeedMs(2200 - Number(event.target.value))}
            className="accent-violet-500"
          />
        </label>
      </header>

      {trace.note && (
        <p className="rounded-lg border border-slate-800 bg-[#161b22] px-3 py-2 text-[11px] text-slate-400">
          {trace.note}
        </p>
      )}

      {/* Explicit error state — never silently fail */}
      {trace.error && (
        <section className="ll-shake rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5">
          <p className="flex items-center gap-1.5 text-xs font-bold text-rose-300">
            <AlertTriangle className="h-4 w-4" />
            {trace.error.type}
            {trace.error.line ? ` · Line ${trace.error.line}` : ""}
          </p>
          {trace.error.message && (
            <p className="mt-1 font-mono text-xs text-rose-200">{trace.error.message}</p>
          )}
          <p className="mt-2 text-[11px] text-slate-200">
            <span className="font-semibold text-indigo-300">Hint:</span>{" "}
            {trace.error.hint ?? ERROR_TYPE_GUIDANCE[trace.error.type] ?? "Inspect the failing line."}
          </p>
        </section>
      )}

      {steps.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-[#161b22]/60 p-5 text-center text-xs text-slate-400">
          {trace.stderr
            ? `Trace failed: ${trace.stderr}`
            : "No executable steps were captured for this snippet."}
        </div>
      ) : (
        <>
          {/* Stepper controls */}
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800 bg-[#161b22] p-2.5">
            <button
              type="button"
              onClick={() => setIndex((value) => Math.max(0, value - 1))}
              className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800"
              aria-label="Previous step"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setPlaying((value) => !value)}
              className="ll-btn-press rounded-lg bg-violet-600 p-1.5 text-white hover:bg-violet-500"
              aria-label={playing ? "Pause" : "Play"}
            >
              {playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => setIndex((value) => Math.min(steps.length - 1, value + 1))}
              className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800"
              aria-label="Next step"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => {
                setIndex(0);
                setPlaying(false);
              }}
              className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800"
              aria-label="Restart"
            >
              <RotateCcw className="h-4 w-4" />
            </button>
            <input
              type="range"
              min={0}
              max={steps.length - 1}
              value={index}
              onChange={(event) => setIndex(Number(event.target.value))}
              className="min-w-[100px] flex-1 accent-violet-500"
              aria-label="Go to step"
            />
            <span className="rounded bg-slate-900 px-2 py-1 font-mono text-[10px] text-slate-300">
              {index + 1} / {steps.length}
            </span>
          </div>

          {/* Clickable Execution Timeline */}
          <section className="rounded-xl border border-slate-800 bg-[#161b22] p-3">
            <p className="mb-2 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              Execution Timeline
            </p>
            <div className="flex flex-wrap gap-1.5">
              {timelineSlice.map(({ s, i }) => (
                <button
                  key={s.order}
                  type="button"
                  onClick={() => setIndex(i)}
                  className={`rounded-md border px-2 py-1 font-mono text-[10px] transition ${
                    i === index
                      ? "border-violet-400 bg-violet-500/30 font-bold text-white ring-2 ring-violet-500/30"
                      : EVENT_COLORS[s.event] ?? "border-slate-700 bg-slate-900 text-slate-400"
                  }`}
                >
                  L{s.line} · {s.event}
                  {s.loop_iteration ? ` #${s.loop_iteration}` : ""}
                </button>
              ))}
            </div>
          </section>

          {/* Current frame + Variables + Call Stack */}
          <div className="grid gap-3 md:grid-cols-2">
            <section className="rounded-xl border border-slate-800 bg-[#161b22] p-3.5">
              <div className="flex items-center justify-between gap-2">
                <p className="flex items-center gap-1.5 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                  <Variable className="h-3.5 w-3.5 text-indigo-400" />
                  Variables
                </p>
                <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-[10px] text-indigo-300">
                  Line {current?.line ?? 1}
                  {highlightedLine === current?.line ? " · active" : ""}
                </span>
              </div>
              <ul className="mt-2.5 space-y-1.5">
                {Object.entries(current?.locals ?? {}).length === 0 && (
                  <li className="text-xs text-slate-500">(no local variables in scope)</li>
                )}
                {Object.entries(current?.locals ?? {}).map(([name, value]) => {
                  const changed = previousLocals[name] !== value;
                  return (
                    <li
                      key={name}
                      className={`flex items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-xs ${
                        changed
                          ? "border-indigo-500/45 bg-indigo-500/15"
                          : "border-slate-800 bg-slate-950/60"
                      }`}
                    >
                      <span className="font-mono font-semibold text-slate-200">{name}</span>
                      <span className="truncate font-mono text-indigo-300">{value}</span>
                    </li>
                  );
                })}
              </ul>
            </section>

            <section className="rounded-xl border border-slate-800 bg-[#161b22] p-3.5">
              <p className="flex items-center gap-1.5 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                <Layers className="h-3.5 w-3.5 text-sky-400" />
                Call Stack &amp; Frames
              </p>
              <ul className="mt-2.5 space-y-1.5">
                {(current?.call_stack ?? []).length === 0 ? (
                  <li className="rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-1.5 font-mono text-xs text-slate-400">
                    &lt;module&gt; frame
                  </li>
                ) : (
                  (current?.call_stack ?? []).map((frame, position) => (
                    <li
                      key={`${frame}-${position}`}
                      style={{ marginLeft: `${Math.min(position, 4) * 10}px` }}
                      className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs ${
                        position === (current?.call_stack.length ?? 0) - 1
                          ? "border-sky-500/40 bg-sky-500/15 text-sky-200"
                          : "border-slate-800 bg-slate-950/60 text-slate-400"
                      }`}
                    >
                      {frame}
                    </li>
                  ))
                )}
              </ul>
              {current?.loop_iteration !== null && current?.loop_iteration !== undefined && (
                <p className="mt-2.5 text-[11px] text-amber-300">
                  Loop / repeat hit: #{current.loop_iteration}
                </p>
              )}
            </section>
          </div>

          {/* Cumulative output */}
          <section className="overflow-hidden rounded-xl border border-slate-800 bg-[#090c10]">
            <p className="flex items-center gap-1.5 border-b border-slate-800 bg-[#161b22] px-3.5 py-1.5 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              <Terminal className="h-3.5 w-3.5 text-emerald-400" />
              Output at Step {index + 1}
            </p>
            <pre className="max-h-40 overflow-auto p-3.5 font-mono text-xs text-emerald-300">
              {cumulativeOutput || <span className="text-slate-600">(no output yet)</span>}
            </pre>
          </section>
        </>
      )}
    </div>
  );
}
