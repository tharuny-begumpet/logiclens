import { useEffect, useMemo, useRef, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Gauge,
  Layers,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  Terminal,
  Variable,
} from "lucide-react";
import type { VizFrame, VizScenario } from "./types";

interface UniversalVisualizerProps {
  scenario: VizScenario;
  compact?: boolean;
  autoPlay?: boolean;
  defaultHeight?: number;
}

const SPEED_OPTIONS = [0.5, 1, 1.5, 2, 3];

export function UniversalVisualizer({
  scenario,
  compact = false,
  autoPlay = false,
  defaultHeight,
}: UniversalVisualizerProps) {
  const [stepIdx, setStepIdx] = useState(0);
  const [playing, setPlaying] = useState(autoPlay);
  const [speedMultiplier, setSpeedMultiplier] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [panelHeight, setPanelHeight] = useState(defaultHeight ?? (compact ? 320 : 480));
  const timerRef = useRef<number | null>(null);
  const resizingRef = useRef(false);

  const frames: VizFrame[] = scenario.frames;
  const current = frames[Math.min(stepIdx, Math.max(0, frames.length - 1))];

  useEffect(() => {
    setStepIdx(0);
    setPlaying(autoPlay);
  }, [scenario.id, scenario.frames.length, autoPlay]);

  useEffect(() => {
    if (!playing || frames.length === 0) return;
    const intervalMs = Math.max(180, Math.round(900 / speedMultiplier));
    timerRef.current = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev >= frames.length - 1) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, intervalMs);
    return () => {
      if (timerRef.current !== null) window.clearInterval(timerRef.current);
    };
  }, [playing, speedMultiplier, frames.length]);

  useEffect(() => {
    function onMove(e: MouseEvent) {
      if (!resizingRef.current) return;
      setPanelHeight((prev) => Math.max(240, Math.min(820, prev + e.movementY)));
    }
    function onUp() {
      resizingRef.current = false;
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, []);

  const maxArrayVal = useMemo(() => {
    if (!current?.array || current.array.length === 0) return 10;
    return Math.max(1, ...current.array.map((v) => Math.abs(v)));
  }, [current?.array]);

  const isSorting = scenario.id === "bubble_sort" || scenario.id === "insertion_sort";

  if (!current) return null;

  return (
    <section
      className={`overflow-hidden rounded-2xl border border-slate-200/90 bg-[#0d1117] text-slate-100 shadow-lg transition-all dark:border-white/10 ${
        isFullscreen ? "fixed inset-4 z-50 flex flex-col shadow-2xl" : "flex flex-col"
      }`}
    >
      {/* Top header */}
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 bg-[#161b22] px-4 py-2.5">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-500/35 bg-indigo-500/15 px-2.5 py-0.5 text-[10px] font-bold tracking-wider text-indigo-300 uppercase">
            {current.actionTag}
          </span>
          <h3 className="truncate text-sm font-bold text-white">{scenario.title}</h3>
          <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
            Time {scenario.timeComplexity}
          </span>
          <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[10px] text-sky-300">
            Space {scenario.spaceComplexity}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setIsFullscreen((v) => !v)}
            aria-label={isFullscreen ? "Exit fullscreen" : "Fullscreen visualization"}
            className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 transition hover:bg-slate-800 hover:text-white"
          >
            {isFullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
          </button>
        </div>
      </header>

      {/* Main animated canvas */}
      <div
        className="flex-1 overflow-auto p-4 space-y-4"
        style={isFullscreen ? undefined : { maxHeight: `${panelHeight}px` }}
      >
        {/* Live narration banner */}
        <div className="ll-fade-in flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-500/25 bg-indigo-500/10 px-3.5 py-2.5 text-xs text-indigo-100">
          <span>{current.caption}</span>
          {current.condition && (
            <span
              className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-bold ${
                current.condition.result
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "bg-rose-500/20 text-rose-300"
              }`}
            >
              {current.condition.expr} → {String(current.condition.result)}
            </span>
          )}
        </div>

        {/* Array / Sorting Bar Visualizer */}
        {current.array && current.array.length > 0 && (
          <div className="rounded-xl border border-slate-800 bg-[#090c10] p-4">
            {isSorting ? (
              <div className="flex h-36 items-end justify-center gap-2">
                {current.array.map((val, idx) => {
                  const isCompare = current.comparing?.includes(idx);
                  const isSwap = current.swapping?.includes(idx);
                  const isSorted = current.sorted?.includes(idx);
                  const isFound = current.foundIndex === idx;
                  const barHeight = Math.max(18, Math.round((Math.abs(val) / maxArrayVal) * 116));
                  return (
                    <div key={`${idx}-${val}`} className="flex flex-1 max-w-[46px] flex-col items-center gap-1">
                      <span className="font-mono text-[10px] text-slate-400">{val}</span>
                      <div
                        className={`w-full rounded-t-lg transition-all duration-300 ${
                          isSwap
                            ? "bg-gradient-to-t from-rose-500 to-orange-400 shadow-[0_0_16px_rgba(244,63,94,0.45)]"
                            : isCompare
                              ? "bg-gradient-to-t from-amber-500 to-yellow-300"
                              : isFound || isSorted
                                ? "bg-gradient-to-t from-emerald-600 to-emerald-400"
                                : "bg-gradient-to-t from-indigo-600 to-violet-400"
                        }`}
                        style={{ height: `${barHeight}px` }}
                      />
                      <span className="font-mono text-[9px] text-slate-600">{idx}</span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="flex flex-wrap items-center justify-center gap-2.5 pt-2 pb-1">
                {current.array.map((val, idx) => {
                  const ptrs = current.pointers?.filter((p) => p.index === idx) ?? [];
                  const isCompare = current.comparing?.includes(idx);
                  const isFound = current.foundIndex === idx;
                  return (
                    <div key={idx} className="flex flex-col items-center gap-1">
                      <div className="flex h-5 items-center gap-1">
                        {ptrs.map((p) => (
                          <span
                            key={p.label}
                            className="ll-pop rounded px-1.5 py-0.5 font-mono text-[9px] font-bold text-slate-950"
                            style={{ backgroundColor: p.color }}
                          >
                            {p.label}
                          </span>
                        ))}
                      </div>
                      <div
                        className={`flex h-12 w-12 items-center justify-center rounded-xl border font-mono text-sm font-bold transition-all duration-300 ${
                          isFound
                            ? "scale-110 border-emerald-400 bg-emerald-500/20 text-emerald-200 shadow-[0_0_18px_rgba(16,185,129,0.4)]"
                            : isCompare
                              ? "scale-105 border-amber-400 bg-amber-500/20 text-amber-200"
                              : "border-slate-700 bg-slate-900 text-slate-100"
                        }`}
                      >
                        {val}
                      </div>
                      <span className="font-mono text-[9px] text-slate-500">[{idx}]</span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* Tree / Graph SVG Visualizer */}
        {current.nodes && current.edges && (
          <div className="flex justify-center overflow-x-auto rounded-xl border border-slate-800 bg-[#090c10] p-3">
            <svg viewBox="0 0 360 206" className="h-48 w-full max-w-[420px]">
              {current.edges.map((edge, idx) => {
                const a = current.nodes!.find((n) => n.id === edge.from);
                const b = current.nodes!.find((n) => n.id === edge.to);
                if (!a || !b) return null;
                return (
                  <line
                    key={idx}
                    x1={a.x}
                    y1={a.y}
                    x2={b.x}
                    y2={b.y}
                    stroke={edge.active ? "#818cf8" : "#334155"}
                    strokeWidth={edge.active ? 2.8 : 1.8}
                    className="transition-all duration-300"
                  />
                );
              })}
              {current.nodes.map((node) => {
                const fill =
                  node.state === "active"
                    ? "#6366f1"
                    : node.state === "visited"
                      ? "#10b981"
                      : node.state === "frontier"
                        ? "#f59e0b"
                        : "#1e293b";
                const stroke =
                  node.state === "active"
                    ? "#c7d2fe"
                    : node.state === "visited"
                      ? "#6ee7b7"
                      : node.state === "frontier"
                        ? "#fde68a"
                        : "#475569";
                return (
                  <g key={node.id} className="transition-transform duration-300">
                    <circle cx={node.x} cy={node.y} r={node.state === "active" ? 20 : 17} fill={fill} stroke={stroke} strokeWidth={2} />
                    <text
                      x={node.x}
                      y={node.y + 4}
                      textAnchor="middle"
                      fill="#f8fafc"
                      fontSize="12"
                      fontWeight="700"
                      fontFamily="monospace"
                    >
                      {node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {/* DP Table Visualizer */}
        {current.dpTable && (
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-[#090c10] p-4">
            <p className="mb-2 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              DP Memo Table
            </p>
            <div className="flex flex-wrap gap-2">
              {current.dpTable.map((cell) => (
                <div
                  key={cell.index}
                  className={`flex w-14 flex-col items-center rounded-xl border p-2 transition-all duration-300 ${
                    cell.updated
                      ? "scale-105 border-emerald-400 bg-emerald-500/20 text-emerald-200 shadow-[0_0_14px_rgba(16,185,129,0.35)]"
                      : cell.active
                        ? "border-indigo-400 bg-indigo-500/20 text-indigo-200"
                        : "border-slate-700 bg-slate-900 text-slate-300"
                  }`}
                >
                  <span className="font-mono text-[9px] text-slate-500">dp[{cell.index}]</span>
                  <span className="mt-0.5 font-mono text-sm font-bold">
                    {cell.value === null ? "·" : cell.value}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Stack / Queue Visualizer */}
        {(current.stack || current.queue) && (
          <div className="grid gap-3 sm:grid-cols-2">
            {current.stack && (
              <div className="rounded-xl border border-slate-800 bg-[#090c10] p-3">
                <p className="mb-2 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                  Stack (LIFO · Top → Bottom)
                </p>
                <div className="flex flex-col-reverse gap-1.5">
                  {current.stack.length === 0 ? (
                    <span className="text-xs text-slate-500">(empty)</span>
                  ) : (
                    current.stack.map((item, idx) => (
                      <div
                        key={`${item}-${idx}`}
                        className="ll-slide-up rounded-lg border border-indigo-500/40 bg-indigo-500/15 px-3 py-1.5 text-center font-mono text-xs font-semibold text-indigo-200"
                      >
                        {item}
                        {idx === current.stack!.length - 1 && (
                          <span className="ml-2 text-[9px] text-indigo-400 uppercase">← top</span>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
            {current.queue && (
              <div className="rounded-xl border border-slate-800 bg-[#090c10] p-3">
                <p className="mb-2 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                  Queue (FIFO · Front → Back)
                </p>
                <div className="flex flex-wrap items-center gap-2">
                  {current.queue.length === 0 ? (
                    <span className="text-xs text-slate-500">(empty)</span>
                  ) : (
                    current.queue.map((item, idx) => (
                      <span
                        key={`${item}-${idx}`}
                        className="ll-pop rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 font-mono text-xs font-semibold text-cyan-200"
                      >
                        {item}
                      </span>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Code + Variables/Memory + Call Stack */}
        <div className={`grid gap-3 ${compact ? "lg:grid-cols-2" : "lg:grid-cols-3"}`}>
          <div className="rounded-xl border border-slate-800 bg-[#090c10] p-3 font-mono text-[11px]">
            <p className="mb-2 font-sans text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              Execution Path
            </p>
            {scenario.code.map((lineText, idx) => {
              const active = idx + 1 === current.line;
              return (
                <div
                  key={idx}
                  className={`flex gap-2.5 rounded px-2 py-0.5 transition-colors ${
                    active ? "bg-indigo-500/25 font-semibold text-white" : "text-slate-400"
                  }`}
                >
                  <span className="w-4 shrink-0 text-right text-slate-600">{idx + 1}</span>
                  <span className="whitespace-pre">{lineText}</span>
                </div>
              );
            })}
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#090c10] p-3">
            <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              <Variable className="h-3.5 w-3.5 text-indigo-400" />
              Memory &amp; Variables
            </p>
            <div className="space-y-1.5">
              {current.variables.map((slot) => (
                <div
                  key={slot.name}
                  className={`flex items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 font-mono text-[11px] transition-all ${
                    slot.changed
                      ? "border-indigo-400/50 bg-indigo-500/15 text-white"
                      : "border-slate-800 bg-slate-900/70 text-slate-300"
                  }`}
                >
                  <span className="flex items-center gap-1.5">
                    <span className="text-[9px] text-slate-500">{slot.address}</span>
                    <span className="font-semibold text-indigo-300">{slot.name}</span>
                  </span>
                  <span className="truncate font-bold text-emerald-300">{slot.value}</span>
                </div>
              ))}
            </div>
          </div>

          {!compact && (
            <div className="rounded-xl border border-slate-800 bg-[#090c10] p-3">
              <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                <Layers className="h-3.5 w-3.5 text-sky-400" />
                Call Stack
              </p>
              <div className="space-y-1.5">
                {current.callStack && current.callStack.length > 0 ? (
                  current.callStack.map((frame, i) => (
                    <div
                      key={`${frame}-${i}`}
                      className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs ${
                        i === current.callStack!.length - 1
                          ? "border-sky-400/50 bg-sky-500/20 text-sky-100"
                          : "border-slate-800 bg-slate-900 text-slate-400"
                      }`}
                    >
                      {frame}
                    </div>
                  ))
                ) : (
                  <p className="font-mono text-xs text-slate-500">&lt;module&gt; frame</p>
                )}
              </div>
              {current.output && (
                <div className="mt-3 rounded-lg border border-slate-800 bg-slate-950 p-2">
                  <p className="flex items-center gap-1 text-[9px] font-semibold text-slate-500 uppercase">
                    <Terminal className="h-3 w-3 text-emerald-400" /> Output
                  </p>
                  <p className="mt-1 font-mono text-xs text-emerald-300">{current.output}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Controls bar */}
      <footer className="flex flex-wrap items-center gap-2 border-t border-slate-800 bg-[#161b22] px-3 py-2.5">
        <button
          type="button"
          onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
          disabled={stepIdx === 0}
          aria-label="Step backward"
          className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => {
            if (stepIdx >= frames.length - 1 && !playing) {
              setStepIdx(0);
              setPlaying(true);
            } else {
              setPlaying((p) => !p);
            }
          }}
          aria-label={playing ? "Pause" : "Play"}
          className="ll-btn-press inline-flex items-center gap-1 rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-400"
        >
          {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          {playing ? "Pause" : "Play"}
        </button>
        <button
          type="button"
          onClick={() => setStepIdx((i) => Math.min(frames.length - 1, i + 1))}
          disabled={stepIdx >= frames.length - 1}
          aria-label="Step forward"
          className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => {
            setStepIdx(0);
            setPlaying(false);
          }}
          aria-label="Replay"
          className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:bg-slate-800"
        >
          <RotateCcw className="h-3.5 w-3.5" />
        </button>

        <input
          type="range"
          min={0}
          max={Math.max(0, frames.length - 1)}
          value={stepIdx}
          onChange={(e) => setStepIdx(Number(e.target.value))}
          className="min-w-[80px] flex-1 accent-indigo-500"
          aria-label="Execution step"
        />

        <span className="font-mono text-[10px] text-slate-400">
          {stepIdx + 1}/{frames.length}
        </span>

        <div className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[10px] text-slate-300">
          <Gauge className="h-3 w-3 text-indigo-400" />
          <select
            value={speedMultiplier}
            onChange={(e) => setSpeedMultiplier(Number(e.target.value))}
            aria-label="Playback speed"
            className="bg-transparent font-mono outline-none"
          >
            {SPEED_OPTIONS.map((spd) => (
              <option key={spd} value={spd} className="bg-slate-900">
                {spd}x
              </option>
            ))}
          </select>
        </div>
      </footer>

      {/* Vertical resize handle */}
      {!isFullscreen && (
        <div
          role="separator"
          aria-orientation="horizontal"
          title="Drag to resize visualizer"
          onMouseDown={() => {
            resizingRef.current = true;
          }}
          className="flex h-2 cursor-row-resize items-center justify-center border-t border-slate-800 bg-[#12161f] hover:bg-indigo-500/20"
        >
          <span className="h-0.5 w-10 rounded-full bg-slate-600" />
        </div>
      )}
    </section>
  );
}
