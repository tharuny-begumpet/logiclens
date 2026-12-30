import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Columns2,
  LogOut,
  Moon,
  Plus,
  Sparkles,
  Sun,
  Trash2,
  User as UserIcon,
} from "lucide-react";
import { AppNav } from "../components/AppNav";
import { VIZ_CONCEPTS, buildVizScenario } from "../components/viz/algorithmGenerators";
import { UniversalVisualizer } from "../components/viz/UniversalVisualizer";
import type { VizConceptId } from "../components/viz/types";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

const CATEGORIES = ["All", "Foundations", "Linear", "Algorithms", "Non-Linear", "DP"] as const;

export function VisualizationPlaygroundPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("All");
  const [selectedId, setSelectedId] = useState<VizConceptId>("binary_search");
  const [compareMode, setCompareMode] = useState(false);
  const [compareId, setCompareId] = useState<VizConceptId>("linear_search");

  // Interactive editable inputs
  const [arrayText, setArrayText] = useState("7, 3, 9, 1, 5, 4, 8");
  const [target, setTarget] = useState(5);
  const [nValue, setNValue] = useState(5);
  const [nodeItems, setNodeItems] = useState<string[]>(["A", "B", "C", "D"]);
  const [newNodeLabel, setNewNodeLabel] = useState("");

  const parsedArray = useMemo(() => {
    const nums = arrayText
      .split(",")
      .map((s) => Number(s.trim()))
      .filter((n) => Number.isFinite(n))
      .slice(0, 12);
    return nums.length > 0 ? nums : [7, 3, 9, 1, 5, 4];
  }, [arrayText]);

  const primaryScenario = useMemo(
    () =>
      buildVizScenario(selectedId, {
        array: parsedArray,
        target,
        n: nValue,
        items: nodeItems,
      }),
    [selectedId, parsedArray, target, nValue, nodeItems]
  );

  const compareScenario = useMemo(
    () =>
      buildVizScenario(compareId, {
        array: parsedArray,
        target,
        n: nValue,
        items: nodeItems,
      }),
    [compareId, parsedArray, target, nValue, nodeItems]
  );

  const filteredConcepts = useMemo(
    () =>
      category === "All"
        ? VIZ_CONCEPTS
        : VIZ_CONCEPTS.filter((c) => c.category === category),
    [category]
  );

  function addItem() {
    const label = newNodeLabel.trim();
    if (!label) return;
    setNodeItems((prev) => [...prev, label].slice(0, 8));
    setNewNodeLabel("");
  }

  function removeItem(index: number) {
    setNodeItems((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen w-full bg-slate-50 text-slate-900 transition-colors dark:bg-[#0b0d13] dark:text-slate-100">
      <header className="ll-glass sticky top-0 z-20 border-b border-slate-200/80 dark:border-white/10">
        <div className="flex w-full flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-indigo-500 text-white shadow-sm">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <p className="text-[10px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
                LogicLens · Interactive Simulator
              </p>
              <h1 className="text-base font-bold tracking-tight sm:text-lg">
                Visualization Playground
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setCompareMode((v) => !v)}
              className={`ll-btn-press inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                compareMode
                  ? "border-indigo-500/50 bg-indigo-500 text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              }`}
            >
              <Columns2 className="h-4 w-4" />
              {compareMode ? "Comparing 2" : "Compare Mode"}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="ll-btn-press inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              to="/profile"
              className="ll-btn-press inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800 sm:text-sm"
            >
              <UserIcon className="h-4 w-4" />
              Profile
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="ll-btn-press inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 hover:border-rose-500/40 hover:text-rose-600 dark:border-white/10 dark:bg-slate-900 dark:text-slate-300 sm:text-sm"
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

      <main className="w-full space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        {/* Category filter + concept selector */}
        <section className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm dark:border-white/10 dark:bg-slate-900/75 dark:shadow-none">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                    category === cat
                      ? "border-indigo-500 bg-indigo-500 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {filteredConcepts.length} interactive simulation(s)
            </p>
          </div>

          <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5">
            {filteredConcepts.map((c) => {
              const active = c.id === selectedId;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={`ll-hover-lift rounded-xl border p-3 text-left transition ${
                    active
                      ? "border-indigo-500 bg-indigo-500/12 text-indigo-700 shadow-sm dark:text-white"
                      : "border-slate-200/80 bg-slate-50/70 text-slate-700 hover:border-indigo-400/50 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-300"
                  }`}
                >
                  <p className="text-xs font-bold">{c.label}</p>
                  <p className="mt-1 font-mono text-[10px] text-slate-500 dark:text-slate-400">
                    Time {c.timeComplexity} · Space {c.spaceComplexity}
                  </p>
                </button>
              );
            })}
          </div>
        </section>

        {/* Live input controls */}
        <section className="grid gap-4 rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm dark:border-white/10 dark:bg-slate-900/75 md:grid-cols-2 xl:grid-cols-4">
          <label className="flex flex-col gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
            Array Values (comma-separated)
            <input
              value={arrayText}
              onChange={(e) => setArrayText(e.target.value)}
              placeholder="7, 3, 9, 1, 5, 4"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 outline-none focus:border-indigo-500 dark:border-white/10 dark:bg-slate-950 dark:text-slate-100"
            />
          </label>

          <label className="flex flex-col gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
            Search / Two-Pointer Target
            <input
              type="number"
              value={target}
              onChange={(e) => setTarget(Number(e.target.value))}
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 outline-none focus:border-indigo-500 dark:border-white/10 dark:bg-slate-950 dark:text-slate-100"
            />
          </label>

          <label className="flex flex-col gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
            Recursion / DP Size (n = {nValue})
            <input
              type="range"
              min={2}
              max={9}
              value={nValue}
              onChange={(e) => setNValue(Number(e.target.value))}
              className="mt-2 accent-indigo-500"
            />
          </label>

          <div className="flex flex-col gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
            <span>Stack / Queue Nodes ({nodeItems.length})</span>
            <div className="flex gap-1.5">
              <input
                value={newNodeLabel}
                onChange={(e) => setNewNodeLabel(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") addItem();
                }}
                placeholder="Add node…"
                className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs outline-none focus:border-indigo-500 dark:border-white/10 dark:bg-slate-950 dark:text-slate-100"
              />
              <button
                type="button"
                onClick={addItem}
                aria-label="Add node"
                className="inline-flex items-center justify-center rounded-xl bg-indigo-500 px-2.5 text-white hover:bg-indigo-400"
              >
                <Plus className="h-4 w-4" />
              </button>
            </div>
            <div className="flex flex-wrap gap-1">
              {nodeItems.map((item, idx) => (
                <button
                  key={`${item}-${idx}`}
                  type="button"
                  onClick={() => removeItem(idx)}
                  title="Remove node"
                  className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-700 hover:bg-rose-500/20 hover:text-rose-500 dark:bg-slate-800 dark:text-slate-300"
                >
                  {item}
                  <Trash2 className="h-2.5 w-2.5" />
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* Visualizer Canvas (single or side-by-side compare mode) */}
        {compareMode ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-4 py-2.5 text-xs">
              <span className="font-semibold text-indigo-700 dark:text-indigo-200">
                Compare against:
              </span>
              <select
                value={compareId}
                onChange={(e) => setCompareId(e.target.value as VizConceptId)}
                className="rounded-lg border border-indigo-400/40 bg-white px-3 py-1 font-medium text-slate-800 dark:bg-slate-900 dark:text-slate-100"
              >
                {VIZ_CONCEPTS.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label} ({c.timeComplexity})
                  </option>
                ))}
              </select>
            </div>
            <div className="grid gap-6 xl:grid-cols-2">
              <UniversalVisualizer scenario={primaryScenario} compact defaultHeight={440} />
              <UniversalVisualizer scenario={compareScenario} compact defaultHeight={440} />
            </div>
          </div>
        ) : (
          <UniversalVisualizer scenario={primaryScenario} defaultHeight={520} />
        )}
      </main>
    </div>
  );
}
