import { useState } from "react";
import {
  BookOpen,
  Brain,
  ChevronDown,
  ChevronUp,
  Code2,
  Lightbulb,
  MessageSquare,
  Puzzle,
  Target,
  XCircle,
} from "lucide-react";
import { ConceptVisualizer } from "../viz/ConceptVisualizer";
import type { MentorResponse } from "../../types/coding";

interface MentorPanelProps {
  mentor: MentorResponse | null;
  loading: boolean;
}

interface SectionProps {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  defaultOpen?: boolean;
}

function Section({ title, icon, children, defaultOpen = true }: SectionProps) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-700">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2.5"
      >
        <span className="flex items-center gap-2 text-xs font-semibold text-slate-700 dark:text-slate-200">
          {icon}
          {title}
        </span>
        {open ? (
          <ChevronUp className="h-3.5 w-3.5 text-slate-400" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
        )}
      </button>
      {open && (
        <div className="border-t border-slate-200 px-3 pb-3 pt-2 dark:border-slate-700">
          {children}
        </div>
      )}
    </div>
  );
}

function HintRow({ level, text }: { level: number; text: string }) {
  const [revealed, setRevealed] = useState(false);
  const colors = [
    "bg-emerald-500/10 border-emerald-500/30 text-emerald-800 dark:text-emerald-200",
    "bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-200",
    "bg-rose-500/10 border-rose-500/30 text-rose-800 dark:text-rose-200",
  ];
  const colorClass = colors[(level - 1) % 3] ?? colors[0];
  return (
    <div className={`rounded-lg border p-2 ${colorClass}`}>
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-bold uppercase">Hint {level}</span>
        {!revealed ? (
          <button
            type="button"
            onClick={() => setRevealed(true)}
            className="rounded-md bg-white/20 px-2 py-0.5 text-[10px] font-semibold"
          >
            Reveal
          </button>
        ) : null}
      </div>
      {revealed ? (
        <p className="mt-1 text-xs">{text}</p>
      ) : (
        <p className="mt-1 text-[11px] opacity-60">Click reveal to see hint {level}.</p>
      )}
    </div>
  );
}

export function MentorPanel({ mentor, loading }: MentorPanelProps) {
  if (loading) {
    return (
      <div className="flex h-full items-center justify-center text-xs text-slate-500 dark:text-slate-400">
        Loading mentor guidance...
      </div>
    );
  }

  if (!mentor) {
    return (
      <div className="flex h-full items-center justify-center px-4 text-center text-xs text-slate-500 dark:text-slate-400">
        Press AI Mentor to get structured guidance for your current stage.
      </div>
    );
  }

  const hintItems = [
    mentor.logic_explanation,
    mentor.alternative_approach,
    mentor.complexity,
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-2.5 overflow-auto p-3">
      <ConceptVisualizer
        hintText={`${mentor.logic_explanation} ${mentor.related_concepts.join(" ")}`}
        compact
        label="Visual Explanation (Auto-Matched)"
      />
      <Section
        title="Understand the Problem"
        icon={<BookOpen className="h-3.5 w-3.5 text-sky-500" />}
        defaultOpen
      >
        <p className="text-xs text-slate-700 dark:text-slate-200">{mentor.logic_explanation}</p>
      </Section>

      <Section
        title="Approach"
        icon={<Target className="h-3.5 w-3.5 text-indigo-500" />}
        defaultOpen
      >
        {mentor.alternative_approach ? (
          <p className="text-xs text-slate-700 dark:text-slate-200">{mentor.alternative_approach}</p>
        ) : (
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Work through one concrete example by hand before choosing a data structure.
          </p>
        )}
      </Section>

      <Section
        title="Pseudocode Guidance"
        icon={<Code2 className="h-3.5 w-3.5 text-violet-500" />}
        defaultOpen={false}
      >
        <p className="text-xs text-slate-600 dark:text-slate-300">
          Turn your approach into numbered plain-language steps. Each line should either
          read input, update state, or decide — nothing else.
        </p>
        <p className="mt-1.5 text-[11px] text-slate-500 dark:text-slate-400">
          Declared complexity: <span className="font-semibold">{mentor.complexity}</span>
        </p>
      </Section>

      <Section
        title="Progressive Hints"
        icon={<Lightbulb className="h-3.5 w-3.5 text-amber-500" />}
        defaultOpen={false}
      >
        <div className="space-y-2">
          {hintItems.slice(0, 3).map((text, index) => (
            <HintRow key={index} level={index + 1} text={text} />
          ))}
        </div>
      </Section>

      <Section
        title="Mistake Analysis"
        icon={<XCircle className="h-3.5 w-3.5 text-rose-500" />}
        defaultOpen={false}
      >
        <ul className="space-y-1">
          {mentor.mistakes.length === 0 ? (
            <li className="text-xs text-slate-500 dark:text-slate-400">No mistakes logged yet.</li>
          ) : (
            mentor.mistakes.map((mistake) => (
              <li key={mistake} className="rounded-lg bg-rose-500/10 px-2.5 py-1.5 text-xs text-rose-800 dark:text-rose-200">
                {mistake}
              </li>
            ))
          )}
        </ul>
      </Section>

      <Section
        title="Learning Feedback"
        icon={<Brain className="h-3.5 w-3.5 text-emerald-500" />}
        defaultOpen={false}
      >
        <div className="space-y-2.5">
          <div>
            <p className="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">
              Related Concepts
            </p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {mentor.related_concepts.map((concept) => (
                <span
                  key={concept}
                  className="rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-medium text-indigo-700 dark:text-indigo-300"
                >
                  {concept}
                </span>
              ))}
            </div>
          </div>
          <div>
            <p className="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">
              Similar Problems
            </p>
            <ul className="mt-1 list-inside list-disc text-xs text-slate-600 dark:text-slate-300">
              {mentor.similar_problems.length === 0 ? (
                <li>None found</li>
              ) : (
                mentor.similar_problems.map((problem) => <li key={problem}>{problem}</li>)
              )}
            </ul>
          </div>
          <div>
            <p className="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">
              Practice Recommendations
            </p>
            <ul className="mt-1 list-inside list-disc text-xs text-slate-600 dark:text-slate-300">
              {mentor.practice_recommendations.map((rec) => <li key={rec}>{rec}</li>)}
            </ul>
          </div>
        </div>
      </Section>

      <Section
        title="Interview Questions"
        icon={<MessageSquare className="h-3.5 w-3.5 text-teal-500" />}
        defaultOpen={false}
      >
        <ul className="list-inside list-disc space-y-1 text-xs text-slate-700 dark:text-slate-200">
          {mentor.interview_questions.map((q) => <li key={q}>{q}</li>)}
        </ul>
      </Section>

      <Section
        title="Complexity"
        icon={<Puzzle className="h-3.5 w-3.5 text-orange-500" />}
        defaultOpen={false}
      >
        <p className="text-xs text-slate-700 dark:text-slate-200">
          Declared: <span className="font-semibold">{mentor.complexity}</span>
        </p>
        <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
          Source: {mentor.source}
        </p>
      </Section>
    </div>
  );
}
