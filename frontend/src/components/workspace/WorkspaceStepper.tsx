import { CheckCircle2, CircleDot, Lock } from "lucide-react";
import type { WorkspaceSessionResponse } from "../../types/workspace";

interface WorkspaceStepperProps {
  session: WorkspaceSessionResponse;
}

type StepState = "locked" | "active" | "complete";

function StepIcon({ state }: { state: StepState }) {
  if (state === "complete") {
    return <CheckCircle2 className="h-4 w-4 text-emerald-500" />;
  }
  if (state === "active") {
    return <CircleDot className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />;
  }
  return <Lock className="h-4 w-4 text-slate-400 dark:text-slate-500" />;
}

export function WorkspaceStepper({ session }: WorkspaceStepperProps) {
  const steps: Array<{ label: string; state: StepState }> = [
    {
      label: "1 · Understand",
      state: session.understand_passed
        ? "complete"
        : session.current_stage >= 1
          ? "active"
          : "locked",
    },
    {
      label: "2 · Approach",
      state: session.explain_unlocked
        ? "complete"
        : session.understand_passed
          ? "active"
          : "locked",
    },
    {
      label: "3 · Explain",
      state: session.stage2_unlocked ? "complete" : session.explain_unlocked ? "active" : "locked",
    },
    {
      label: "4 · Pseudocode",
      state: session.stage3_unlocked ? "complete" : session.stage2_unlocked ? "active" : "locked",
    },
    {
      label: "5 · Code",
      state: session.status === "completed" ? "complete" : session.stage3_unlocked ? "active" : "locked",
    },
  ];

  return (
    <ol className="flex flex-wrap items-center gap-2">
      {steps.map((step, index) => (
        <li key={step.label} className="flex items-center gap-2">
          <span
            className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold ${
              step.state === "complete"
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                : step.state === "active"
                  ? "border-indigo-500/40 bg-indigo-500/10 text-indigo-700 dark:text-indigo-300"
                  : "border-slate-200 bg-slate-50 text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400"
            }`}
          >
            <StepIcon state={step.state} />
            {step.label}
          </span>
          {index < steps.length - 1 && (
            <span className="hidden h-px w-6 bg-slate-200 sm:block dark:bg-slate-700" />
          )}
        </li>
      ))}
    </ol>
  );
}
