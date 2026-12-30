import { Link } from "react-router-dom";
import { Bug, FolderCode, Sparkles } from "lucide-react";
import { AppNav } from "../components/AppNav";

const OPTIONS = [
  {
    to: "/coding/problems",
    icon: <FolderCode className="h-7 w-7 text-indigo-500 dark:text-indigo-300" />,
    title: "Solve Problems",
    body: "Practice the full bank — beginner through hard — across variables, loops, OOP, Pandas, SQL, DSA and more.",
    cta: "Open Problem Bank",
  },
  {
    to: "/coding/custom",
    icon: <Sparkles className="h-7 w-7 text-emerald-500 dark:text-emerald-300" />,
    title: "Solve Custom Problem",
    body: "Paste a problem from a mentor, teacher, interview, or coding platform and LogicLens builds the workspace.",
    cta: "Paste a Problem",
  },
  {
    to: "/coding/debug",
    icon: <Bug className="h-7 w-7 text-rose-500 dark:text-rose-300" />,
    title: "Debug Existing Code",
    body: "Bring code that fails. Analyze syntax, logic, runtime and edge cases, then climb the six-level hint ladder.",
    cta: "Debug Code",
  },
];

export function CodingHubPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6">
          <p className="text-[11px] font-semibold tracking-[0.2em] text-indigo-600 uppercase dark:text-indigo-400">
            LogicLens · Think Before You Code
          </p>
          <h1 className="text-lg font-bold tracking-tight sm:text-xl">Coding Workspace</h1>
        </div>
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6">
          <AppNav />
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="grid gap-6 md:grid-cols-3">
          {OPTIONS.map((option) => (
            <Link
              key={option.to}
              to={option.to}
              className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-indigo-500/40 dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none"
            >
              {option.icon}
              <h2 className="text-base font-bold text-slate-900 dark:text-white">{option.title}</h2>
              <p className="flex-1 text-sm text-slate-600 dark:text-slate-300">{option.body}</p>
              <span className="mt-2 inline-flex w-fit rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white">
                {option.cta}
              </span>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
