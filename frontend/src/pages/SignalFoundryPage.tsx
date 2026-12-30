import { useEffect, useMemo, useState } from "react";
import type { CSSProperties } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import Editor from "@monaco-editor/react";
import {
  Award,
  CheckCircle2,
  Coins,
  GripVertical,
  Loader2,
  Lock,
  LockOpen,
  LogOut,
  Moon,
  Play,
  Radio,
  Sparkles,
  Sun,
  Trophy,
  User as UserIcon,
  Zap,
} from "lucide-react";
import { AppNav } from "../components/AppNav";
import { buildVizScenario } from "../components/viz/algorithmGenerators";
import { UniversalVisualizer } from "../components/viz/UniversalVisualizer";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { FOUNDRY_MISSIONS, type FoundryMission } from "../data/signalFoundryMissions";
import { runPyodideQuick } from "../utils/pyodideTrace";

const PROGRESS_STORAGE_KEY = "logiclens.signalFoundry.v1";

interface FoundryProgress {
  completedIds: number[];
  xp: number;
  coins: number;
  badges: string[];
}

const DEFAULT_PROGRESS: FoundryProgress = {
  completedIds: [],
  xp: 0,
  coins: 0,
  badges: [],
};

function readProgress(): FoundryProgress {
  try {
    const raw = window.localStorage.getItem(PROGRESS_STORAGE_KEY);
    if (!raw) return DEFAULT_PROGRESS;
    const parsed = JSON.parse(raw) as Partial<FoundryProgress>;
    return {
      completedIds: Array.isArray(parsed.completedIds) ? parsed.completedIds : [],
      xp: typeof parsed.xp === "number" ? parsed.xp : 0,
      coins: typeof parsed.coins === "number" ? parsed.coins : 0,
      badges: Array.isArray(parsed.badges) ? parsed.badges : [],
    };
  } catch {
    return DEFAULT_PROGRESS;
  }
}

type MissionPhase =
  | "intro"
  | "understand"
  | "pattern"
  | "logic"
  | "visualize"
  | "code"
  | "victory";

const PHASE_STEPS: ReadonlyArray<{ id: MissionPhase; label: string }> = [
  { id: "intro", label: "Briefing" },
  { id: "understand", label: "Understand" },
  { id: "pattern", label: "Pattern" },
  { id: "logic", label: "Logic Build" },
  { id: "visualize", label: "Visualize" },
  { id: "code", label: "Code Lock" },
  { id: "victory", label: "Complete" },
];

const CONFETTI_COLORS = ["#38bdf8", "#818cf8", "#34d399", "#fbbf24", "#f472b6"];

function shuffledCopy(items: string[]): string[] {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = (i * 7 + 3) % (i + 1); // deterministic initial shuffle
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  if (copy.every((v, idx) => v === items[idx]) && copy.length > 1) {
    [copy[0], copy[1]] = [copy[1], copy[0]];
  }
  return copy;
}

/** Original animated SVG courier drone — Nova. */
function NovaDrone({ mood }: { mood: "idle" | "happy" | "thinking" }) {
  const eyeColor = mood === "happy" ? "#34d399" : mood === "thinking" ? "#fbbf24" : "#38bdf8";
  return (
    <div className={`relative shrink-0 ${mood === "happy" ? "ll-pop" : "ll-float"}`}>
      <svg width="78" height="78" viewBox="0 0 80 80" aria-label="Nova AI drone guide">
        {/* Glow ring */}
        <circle cx="40" cy="40" r="34" fill={eyeColor} fillOpacity="0.12" />
        {/* Antenna */}
        <line x1="40" y1="12" x2="40" y2="23" stroke="#94a3b8" strokeWidth="2.5" strokeLinecap="round" />
        <circle cx="40" cy="10" r="4" fill={eyeColor} />
        {/* Side thrusters */}
        <rect x="10" y="34" width="10" height="16" rx="4" fill="#334155" stroke="#64748b" strokeWidth="1.5" />
        <rect x="60" y="34" width="10" height="16" rx="4" fill="#334155" stroke="#64748b" strokeWidth="1.5" />
        {/* Hover jets */}
        <ellipse cx="15" cy="54" rx="4" ry="6" fill={eyeColor} fillOpacity="0.45" />
        <ellipse cx="65" cy="54" rx="4" ry="6" fill={eyeColor} fillOpacity="0.45" />
        {/* Chassis */}
        <rect x="19" y="23" width="42" height="34" rx="14" fill="#0f172a" stroke="#64748b" strokeWidth="2" />
        {/* Visor */}
        <rect x="26" y="31" width="28" height="15" rx="7" fill="#020617" />
        {/* Eyes */}
        <circle cx="34" cy="38.5" r="3.5" fill={eyeColor} />
        <circle cx="46" cy="38.5" r="3.5" fill={eyeColor} />
        {/* Status strip */}
        <rect x="33" y="50" width="14" height="3" rx="1.5" fill={eyeColor} fillOpacity="0.7" />
      </svg>
    </div>
  );
}

/** Sortable conveyor logic block for @dnd-kit. */
function LogicBlock({ id, index, label }: { id: string; index: number; label: string }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id });
  const style: CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.8 : 1,
  };
  return (
    <li
      ref={setNodeRef}
      style={style}
      className={`flex items-center gap-3 rounded-xl border px-3.5 py-3 transition-shadow ${
        isDragging
          ? "border-cyan-400 bg-cyan-500/20 shadow-lg shadow-cyan-500/25"
          : "border-white/10 bg-slate-900/90 hover:border-cyan-400/50"
      }`}
    >
      <button
        type="button"
        {...attributes}
        {...listeners}
        aria-label="Drag instruction"
        className="cursor-grab rounded p-1 text-slate-400 hover:bg-white/5 hover:text-cyan-300"
      >
        <GripVertical className="h-4 w-4" />
      </button>
      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-cyan-500/15 font-mono text-xs font-bold text-cyan-300">
        {index + 1}
      </span>
      <span className="text-sm font-medium text-slate-100">{label}</span>
    </li>
  );
}

export function SignalFoundryPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [progress, setProgress] = useState<FoundryProgress>(readProgress);
  const [missionId, setMissionId] = useState<number>(FOUNDRY_MISSIONS[0].id);
  const [phase, setPhase] = useState<MissionPhase>("intro");

  // Mission interactive states
  const [understandChecked, setUnderstandChecked] = useState(false);
  const [patternChoice, setPatternChoice] = useState("");
  const [patternError, setPatternError] = useState<string | null>(null);
  const [logicOrder, setLogicOrder] = useState<string[]>([]);
  const [logicError, setLogicError] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [runLoading, setRunLoading] = useState(false);
  const [runOutput, setRunOutput] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [showCelebration, setShowCelebration] = useState(false);

  const mission: FoundryMission = useMemo(
    () => FOUNDRY_MISSIONS.find((m) => m.id === missionId) ?? FOUNDRY_MISSIONS[0],
    [missionId]
  );

  const vizScenario = useMemo(() => buildVizScenario(mission.vizConcept), [mission.vizConcept]);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  );

  useEffect(() => {
    window.localStorage.setItem(PROGRESS_STORAGE_KEY, JSON.stringify(progress));
  }, [progress]);

  // Reset mission workspace cleanly when switching missions
  useEffect(() => {
    setPhase("intro");
    setUnderstandChecked(false);
    setPatternChoice("");
    setPatternError(null);
    setLogicOrder(shuffledCopy(mission.correctSteps));
    setLogicError(null);
    setCode(mission.starterCode);
    setRunOutput(null);
    setRunError(null);
    setShowCelebration(false);
  }, [mission]);

  const level = Math.floor(progress.xp / 300) + 1;

  function isMissionUnlocked(id: number): boolean {
    if (id === 1) return true;
    return progress.completedIds.includes(id - 1) || progress.completedIds.includes(id);
  }

  function handleCheckPattern() {
    if (patternChoice === mission.correctPattern) {
      setPatternError(null);
      setPhase("logic");
    } else {
      setPatternError("Not quite — re-read Nova's clue and match the core mechanism.");
    }
  }

  function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      setLogicOrder((prev) => {
        const oldIdx = prev.indexOf(String(active.id));
        const newIdx = prev.indexOf(String(over.id));
        return oldIdx < 0 || newIdx < 0 ? prev : arrayMove(prev, oldIdx, newIdx);
      });
    }
  }

  function handleCheckLogicOrder() {
    const ok = logicOrder.every((step, idx) => step === mission.correctSteps[idx]);
    if (ok) {
      setLogicError(null);
      setPhase("visualize");
    } else {
      setLogicError("Sequence mismatch — check which packet step must execute before the next.");
    }
  }

  async function handleRunMissionCode() {
    setRunLoading(true);
    setRunOutput(null);
    setRunError(null);
    try {
      const result = await runPyodideQuick(code);
      if (result.error) {
        setRunError(`${result.error.type}: ${result.error.message}`);
        return;
      }
      const actual = result.stdout.trim();
      setRunOutput(actual);
      if (actual === mission.expectedOutput.trim()) {
        // Award XP, Coins, Badge once per mission
        setProgress((prev) => {
          if (prev.completedIds.includes(mission.id)) return prev;
          return {
            completedIds: [...prev.completedIds, mission.id],
            xp: prev.xp + mission.xpReward,
            coins: prev.coins + mission.coinReward,
            badges: prev.badges.includes(mission.badge)
              ? prev.badges
              : [...prev.badges, mission.badge],
          };
        });
        setShowCelebration(true);
        setPhase("victory");
      } else {
        setRunError(`Expected "${mission.expectedOutput}", got "${actual || "(empty)"}".`);
      }
    } finally {
      setRunLoading(false);
    }
  }

  function goToNextMission() {
    const next = FOUNDRY_MISSIONS.find((m) => m.id === mission.id + 1);
    if (next) {
      setMissionId(next.id);
    } else {
      setPhase("intro");
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const droneMood: "idle" | "happy" | "thinking" =
    phase === "victory" ? "happy" : patternError || logicError || runError ? "thinking" : "idle";

  return (
    <div className="relative min-h-screen w-full overflow-hidden bg-[#070b14] text-slate-100">
      {/* Orbital relay ambient lighting */}
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -top-28 left-1/3 h-96 w-[44rem] rounded-full bg-cyan-500/12 blur-[140px]" />
        <div className="absolute right-0 bottom-0 h-80 w-96 rounded-full bg-indigo-600/15 blur-[130px]" />
        <div
          className="absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage:
              "radial-gradient(#38bdf8 1px, transparent 1px)",
            backgroundSize: "32px 32px",
          }}
        />
      </div>

      {/* Victory confetti overlay */}
      {showCelebration && (
        <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-40 overflow-hidden">
          {Array.from({ length: 30 }).map((_, i) => (
            <span
              key={i}
              className="absolute top-0 h-2.5 w-2.5 rounded-sm"
              style={{
                left: `${(i * 3.4) % 100}%`,
                backgroundColor: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
                animation: `ll-confetti-fall ${2200 + (i % 5) * 400}ms linear ${(i * 90) % 1200}ms infinite`,
              }}
            />
          ))}
        </div>
      )}

      {/* Header */}
      <header className="ll-glass sticky top-0 z-20 border-b border-white/10">
        <div className="flex w-full flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-indigo-600 text-white shadow-lg shadow-cyan-500/25">
              <Radio className="h-4 w-4" />
            </div>
            <div>
              <p className="text-[10px] font-bold tracking-[0.2em] text-cyan-400 uppercase">
                LogicLens · Orbital Game
              </p>
              <h1 className="text-base font-bold tracking-tight text-white sm:text-lg">
                Signal Foundry
              </h1>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-3 py-1 text-xs font-bold text-indigo-200">
              Lv.{level}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-cyan-400/30 bg-cyan-500/15 px-3 py-1 text-xs font-semibold text-cyan-200">
              <Zap className="h-3.5 w-3.5" />
              {progress.xp} XP
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/30 bg-amber-500/15 px-3 py-1 text-xs font-semibold text-amber-200">
              <Coins className="h-3.5 w-3.5" />
              {progress.coins}
            </span>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-white/10 bg-slate-900 text-slate-300 hover:bg-slate-800"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              to="/profile"
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <UserIcon className="h-4 w-4" />
              Profile
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-300 hover:border-rose-500/40 hover:text-rose-300"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        </div>
        <div className="w-full overflow-x-auto px-4 pb-3 sm:px-6 lg:px-8">
          <AppNav />
        </div>
      </header>

      <main className="relative z-10 grid w-full gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[290px_1fr] lg:px-8">
        {/* Left Mission Selector Sidebar */}
        <aside className="space-y-4">
          <div className="rounded-2xl border border-white/10 bg-slate-900/70 p-4 backdrop-blur">
            <p className="mb-3 text-[11px] font-bold tracking-wider text-cyan-400 uppercase">
              Relay Missions ({progress.completedIds.length}/{FOUNDRY_MISSIONS.length})
            </p>
            <ul className="space-y-2">
              {FOUNDRY_MISSIONS.map((m) => {
                const unlocked = isMissionUnlocked(m.id);
                const done = progress.completedIds.includes(m.id);
                const active = m.id === mission.id;
                return (
                  <li key={m.id}>
                    <button
                      type="button"
                      disabled={!unlocked}
                      onClick={() => setMissionId(m.id)}
                      className={`ll-hover-lift flex w-full items-center justify-between gap-2 rounded-xl border p-3 text-left transition ${
                        active
                          ? "border-cyan-400/60 bg-cyan-500/15 text-white shadow-md shadow-cyan-500/10"
                          : done
                            ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-200"
                            : unlocked
                              ? "border-white/10 bg-slate-950/60 text-slate-300 hover:border-white/25"
                              : "cursor-not-allowed border-white/5 bg-slate-950/30 text-slate-600"
                      }`}
                    >
                      <div>
                        <p className="font-mono text-[10px] opacity-75">{m.code} · {m.sector}</p>
                        <p className="text-xs font-bold">{m.title}</p>
                      </div>
                      {done ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                      ) : unlocked ? (
                        <LockOpen className="h-4 w-4 shrink-0 text-cyan-400" />
                      ) : (
                        <Lock className="h-4 w-4 shrink-0" />
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>

          {/* Badges cabinet */}
          <div className="rounded-2xl border border-white/10 bg-slate-900/70 p-4 backdrop-blur">
            <p className="mb-2.5 flex items-center gap-1.5 text-[11px] font-bold tracking-wider text-amber-300 uppercase">
              <Award className="h-4 w-4" />
              Earned Badges ({progress.badges.length})
            </p>
            {progress.badges.length === 0 ? (
              <p className="text-xs text-slate-500">Complete missions to unlock orbital badges.</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {progress.badges.map((b) => (
                  <span
                    key={b}
                    className="ll-pop rounded-full border border-amber-400/35 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-200"
                  >
                    {b}
                  </span>
                ))}
              </div>
            )}
          </div>
        </aside>

        {/* Main Interactive Stage */}
        <section className="space-y-5">
          {/* Mission Progression Bar */}
          <ol className="flex flex-wrap items-center gap-2 rounded-2xl border border-white/10 bg-slate-900/70 p-3 backdrop-blur">
            {PHASE_STEPS.map((st, idx) => {
              const currentIdx = PHASE_STEPS.findIndex((p) => p.id === phase);
              const done = idx < currentIdx || phase === "victory";
              const active = st.id === phase;
              return (
                <li key={st.id} className="flex items-center gap-2">
                  <span
                    className={`rounded-full border px-3 py-1 text-[11px] font-semibold transition ${
                      done
                        ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                        : active
                          ? "ll-pulse-glow border-cyan-400/60 bg-cyan-500/20 text-white"
                          : "border-white/10 bg-slate-950/60 text-slate-500"
                    }`}
                  >
                    {idx + 1}. {st.label}
                  </span>
                </li>
              );
            })}
          </ol>

          {/* Animated AI Guide (Nova) Banner */}
          <div className="ll-slide-up flex flex-col items-start gap-4 rounded-2xl border border-cyan-500/25 bg-gradient-to-r from-slate-900/90 via-cyan-950/40 to-indigo-950/50 p-5 sm:flex-row sm:items-center">
            <NovaDrone mood={droneMood} />
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded bg-cyan-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-300">
                  {mission.code} · {mission.sector}
                </span>
                <span className="text-[11px] font-semibold text-indigo-300">
                  Nova · AI Relay Guide
                </span>
              </div>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-200">{mission.aiGuide}</p>
            </div>
          </div>

          {/* Animated Phase Card */}
          <div key={`${mission.id}-${phase}`} className="ll-room-enter rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-2xl backdrop-blur">
            {phase === "intro" && (
              <div className="space-y-5">
                <div>
                  <h2 className="text-2xl font-extrabold text-white">{mission.title}</h2>
                  <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-300">
                    {mission.story}
                  </p>
                </div>
                <div className="flex flex-wrap gap-3 text-xs">
                  <span className="rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3 py-1 font-semibold text-cyan-200">
                    Reward: +{mission.xpReward} XP
                  </span>
                  <span className="rounded-full border border-amber-400/30 bg-amber-500/10 px-3 py-1 font-semibold text-amber-200">
                    +{mission.coinReward} Coins
                  </span>
                  <span className="rounded-full border border-violet-400/30 bg-violet-500/10 px-3 py-1 font-semibold text-violet-200">
                    Badge: {mission.badge}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setPhase("understand")}
                  className="ll-btn-press inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-500 px-6 py-3 text-sm font-bold text-white shadow-lg shadow-cyan-500/25 hover:from-cyan-400 hover:to-indigo-400"
                >
                  <Sparkles className="h-4 w-4" />
                  Start Mission Briefing
                </button>
              </div>
            )}

            {phase === "understand" && (
              <div className="space-y-5">
                <h2 className="text-xl font-bold text-white">Understand the Signal Contract</h2>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-2xl border border-white/10 bg-slate-950/70 p-4">
                    <p className="text-[10px] font-bold text-cyan-400 uppercase">Input Packet</p>
                    <p className="mt-1 font-mono text-sm font-semibold text-white">
                      {mission.sampleInput}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-slate-950/70 p-4">
                    <p className="text-[10px] font-bold text-emerald-400 uppercase">Expected Output</p>
                    <p className="mt-1 font-mono text-sm font-semibold text-emerald-300">
                      {mission.expectedOutput}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-slate-950/70 p-4">
                    <p className="text-[10px] font-bold text-indigo-400 uppercase">Objective</p>
                    <p className="mt-1 text-xs text-slate-300">{mission.goal}</p>
                  </div>
                </div>
                <label className="flex cursor-pointer items-center gap-2.5 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    checked={understandChecked}
                    onChange={(e) => setUnderstandChecked(e.target.checked)}
                    className="h-4 w-4 accent-cyan-400"
                  />
                  I understand the input, expected output, and mission goal.
                </label>
                <button
                  type="button"
                  disabled={!understandChecked}
                  onClick={() => setPhase("pattern")}
                  className="ll-btn-press rounded-xl bg-indigo-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-400 disabled:opacity-45"
                >
                  Continue to Pattern Recognition
                </button>
              </div>
            )}

            {phase === "pattern" && (
              <div className="space-y-4">
                <h2 className="text-xl font-bold text-white">Identify the Core Pattern</h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {mission.patternOptions.map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => {
                        setPatternChoice(opt);
                        setPatternError(null);
                      }}
                      className={`ll-hover-lift rounded-2xl border p-4 text-left text-sm font-semibold transition ${
                        patternChoice === opt
                          ? "border-cyan-400 bg-cyan-500/20 text-white"
                          : "border-white/10 bg-slate-950/60 text-slate-300 hover:border-white/25"
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
                {patternError && (
                  <p className="ll-shake rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
                    {patternError}
                  </p>
                )}
                <button
                  type="button"
                  disabled={!patternChoice}
                  onClick={handleCheckPattern}
                  className="ll-btn-press rounded-xl bg-cyan-500 px-5 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-45"
                >
                  Verify Pattern
                </button>
              </div>
            )}

            {phase === "logic" && (
              <div className="space-y-4">
                <div>
                  <h2 className="text-xl font-bold text-white">Interactive Logic Challenge</h2>
                  <p className="mt-1 text-xs text-slate-400">{mission.challengePrompt}</p>
                </div>
                <DndContext
                  sensors={sensors}
                  collisionDetection={closestCenter}
                  onDragEnd={handleDragEnd}
                >
                  <SortableContext items={logicOrder} strategy={verticalListSortingStrategy}>
                    <ul className="space-y-2.5">
                      {logicOrder.map((step, idx) => (
                        <LogicBlock key={step} id={step} index={idx} label={step} />
                      ))}
                    </ul>
                  </SortableContext>
                </DndContext>
                {logicError && (
                  <p className="ll-shake rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
                    {logicError}
                  </p>
                )}
                <button
                  type="button"
                  onClick={handleCheckLogicOrder}
                  className="ll-btn-press rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-500 px-5 py-2.5 text-sm font-semibold text-white hover:from-cyan-400 hover:to-indigo-400"
                >
                  Energize Relay Logic
                </button>
              </div>
            )}

            {phase === "visualize" && (
              <div className="space-y-4">
                <div>
                  <h2 className="text-xl font-bold text-white">See It Execute Before Coding</h2>
                  <p className="mt-1 text-xs text-slate-400">
                    Step through the simulation below to lock in your intuition — then unlock the code editor!
                  </p>
                </div>
                <UniversalVisualizer scenario={vizScenario} autoPlay defaultHeight={380} />
                <button
                  type="button"
                  onClick={() => setPhase("code")}
                  className="ll-btn-press inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-6 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/25 hover:from-emerald-400 hover:to-cyan-400"
                >
                  <LockOpen className="h-4 w-4" />
                  Unlock Code Editor
                </button>
              </div>
            )}

            {phase === "code" && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="flex items-center gap-2 text-xl font-bold text-white">
                      <LockOpen className="h-5 w-5 text-emerald-400" />
                      Code Editor Unlocked
                    </h2>
                    <p className="text-xs text-slate-400">
                      Goal: {mission.goal} · Expected output:{" "}
                      <span className="font-mono text-emerald-300">{mission.expectedOutput}</span>
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleRunMissionCode()}
                    disabled={runLoading}
                    className="ll-btn-press inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-60"
                  >
                    {runLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                    {runLoading ? "Running…" : "Run & Transmit"}
                  </button>
                </div>

                <div className="overflow-hidden rounded-2xl border border-white/10">
                  <Editor
                    height="280px"
                    language="python"
                    value={code}
                    onChange={(v) => setCode(v ?? "")}
                    theme="vs-dark"
                    options={{ fontSize: 14, minimap: { enabled: false }, scrollBeyondLastLine: false }}
                  />
                </div>

                {runOutput !== null && (
                  <div className="rounded-xl border border-slate-700 bg-[#090c10] p-3 font-mono text-xs">
                    <span className="text-slate-500">stdout: </span>
                    <span className="text-emerald-300">{runOutput || "(empty)"}</span>
                  </div>
                )}

                {runError && (
                  <div className="ll-shake rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200">
                    {runError}
                  </div>
                )}
              </div>
            )}

            {phase === "victory" && (
              <div className="ll-pop flex flex-col items-center space-y-5 py-6 text-center">
                <div className="ll-float flex h-20 w-20 items-center justify-center rounded-3xl bg-gradient-to-br from-emerald-400 to-cyan-500 text-slate-950 shadow-[0_0_50px_rgba(16,185,129,0.45)]">
                  <Trophy className="h-10 w-10" />
                </div>
                <div>
                  <p className="text-xs font-bold tracking-[0.2em] text-emerald-400 uppercase">
                    Sector Restored
                  </p>
                  <h2 className="mt-1 text-3xl font-extrabold text-white">
                    {mission.title} Complete!
                  </h2>
                </div>
                <div className="flex flex-wrap justify-center gap-3">
                  <span className="rounded-2xl border border-cyan-400/40 bg-cyan-500/15 px-4 py-2 text-sm font-bold text-cyan-200">
                    +{mission.xpReward} XP
                  </span>
                  <span className="rounded-2xl border border-amber-400/40 bg-amber-500/15 px-4 py-2 text-sm font-bold text-amber-200">
                    +{mission.coinReward} Coins
                  </span>
                  <span className="rounded-2xl border border-violet-400/40 bg-violet-500/15 px-4 py-2 text-sm font-bold text-violet-200">
                    Badge: {mission.badge}
                  </span>
                </div>
                <div className="flex flex-wrap gap-3">
                  {mission.id < FOUNDRY_MISSIONS.length ? (
                    <button
                      type="button"
                      onClick={goToNextMission}
                      className="ll-btn-press rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-6 py-3 text-sm font-bold text-slate-950 hover:from-emerald-400 hover:to-cyan-400"
                    >
                      Unlock Next Mission →
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setMissionId(1)}
                      className="ll-btn-press rounded-xl bg-gradient-to-r from-indigo-500 to-cyan-500 px-6 py-3 text-sm font-bold text-white"
                    >
                      Replay From Mission 1
                    </button>
                  )}
                  <Link
                    to="/playground"
                    className="rounded-xl border border-white/15 bg-slate-800 px-5 py-3 text-sm font-semibold text-white hover:bg-slate-700"
                  >
                    Open Viz Playground
                  </Link>
                </div>
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
