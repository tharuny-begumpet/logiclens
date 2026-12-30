import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut, Moon, Rocket, Sun } from "lucide-react";
import { extractApiError } from "../api/client";
import { createCustomProblem } from "../api/coding";
import { AppNav } from "../components/AppNav";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { CODING_LANGUAGE_OPTIONS, type CodingLanguageValue } from "../types/coding";

const inputClass =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200";

export function CodingCustomProblemPage() {
  const { logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [sampleInput, setSampleInput] = useState("");
  const [sampleOutput, setSampleOutput] = useState("");
  const [constraints, setConstraints] = useState("");
  const [language, setLanguage] = useState<CodingLanguageValue>("python");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleStart() {
    setError(null);
    if (title.trim().length < 3 || description.trim().length < 10) {
      setError("Provide a title and at least a couple of sentences of description.");
      return;
    }
    setBusy(true);
    try {
      const created = await createCustomProblem({
        title,
        description,
        sample_input: sampleInput || null,
        sample_output: sampleOutput || null,
        constraints: constraints || null,
        language,
      });
      navigate(`/coding/workspace/${created.session.problem.id}`);
    } catch (err) {
      setError(extractApiError(err, "Failed to create the custom workspace."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
              Coding Workspace · Paste Problem
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">Solve Custom Problem</h1>
          </div>
          <div className="flex items-center gap-2.5">
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button type="button" onClick={() => void logout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 sm:text-sm">
              <LogOut className="h-4 w-4" />Sign out
            </button>
          </div>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6"><AppNav /></div>
      </header>

      <main className="mx-auto max-w-3xl space-y-4 px-4 py-8 sm:px-6">
        {error && (
          <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
            {error}
          </p>
        )}

        <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
          <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Problem Title
            <input value={title} onChange={(e) => setTitle(e.target.value)} className={inputClass} placeholder="Two Sum Variant" />
          </label>
          <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Problem Description
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={7}
              className={inputClass} placeholder="Paste the full statement here..." />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
              Sample Input (optional)
              <textarea value={sampleInput} onChange={(e) => setSampleInput(e.target.value)} rows={3} className={inputClass} />
            </label>
            <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
              Sample Output (optional)
              <textarea value={sampleOutput} onChange={(e) => setSampleOutput(e.target.value)} rows={3} className={inputClass} />
            </label>
          </div>
          <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Constraints (optional)
            <textarea value={constraints} onChange={(e) => setConstraints(e.target.value)} rows={2} className={inputClass} />
          </label>
          <label className="flex flex-col gap-1.5 text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
            Language
            <select value={language} onChange={(e) => setLanguage(e.target.value as CodingLanguageValue)} className={inputClass}>
              {CODING_LANGUAGE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </label>
          <button type="button" onClick={() => void handleStart()} disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50">
            <Rocket className="h-4 w-4" />
            {busy ? "Building workspace..." : "Start Solving"}
          </button>
        </section>
      </main>
    </div>
  );
}
