import { useEffect, useState } from "react";
import { Clock, Download, GitCompare, Trash2 } from "lucide-react";
import type { CodingLanguageValue } from "../../types/coding";

export interface AttemptRecord {
  id: string;
  timestamp: number;
  code: string;
  language: CodingLanguageValue;
  status: "accepted" | "partial" | "rejected" | "run_only";
  passed: number;
  total: number;
  verdictSummary: string;
}

interface AttemptsHistoryProps {
  problemId: number;
  currentCode: string;
  onLoadAttempt: (code: string, language: CodingLanguageValue) => void;
}

const STORAGE_PREFIX = "logiclens.attempts.";
const MAX_ATTEMPTS = 20;

function storageKey(problemId: number): string {
  return `${STORAGE_PREFIX}${problemId}`;
}

export function loadAttempts(problemId: number): AttemptRecord[] {
  try {
    const raw = window.localStorage.getItem(storageKey(problemId));
    if (!raw) return [];
    return JSON.parse(raw) as AttemptRecord[];
  } catch {
    return [];
  }
}

export function saveAttempt(problemId: number, attempt: Omit<AttemptRecord, "id">): void {
  const records = loadAttempts(problemId);
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const updated = [{ ...attempt, id }, ...records].slice(0, MAX_ATTEMPTS);
  try {
    window.localStorage.setItem(storageKey(problemId), JSON.stringify(updated));
  } catch {
    // quota exceeded
  }
}

export function AttemptsHistory({
  problemId,
  currentCode,
  onLoadAttempt,
}: AttemptsHistoryProps) {
  const [attempts, setAttempts] = useState<AttemptRecord[]>([]);
  const [diffBase, setDiffBase] = useState<AttemptRecord | null>(null);

  useEffect(() => {
    setAttempts(loadAttempts(problemId));
  }, [problemId]);

  function handleDeleteAttempt(id: string) {
    const updated = attempts.filter((a) => a.id !== id);
    setAttempts(updated);
    try {
      window.localStorage.setItem(storageKey(problemId), JSON.stringify(updated));
    } catch {
      // quota exceeded
    }
  }

  function handleDownload(attempt: AttemptRecord) {
    const blob = new Blob([attempt.code], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `attempt-${new Date(attempt.timestamp).toISOString().slice(0, 10)}.${attempt.language}`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  const badgeColors: Record<string, string> = {
    accepted: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
    partial: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
    rejected: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
    run_only: "bg-slate-500/10 text-slate-600 dark:text-slate-300",
  };

  const renderDiff = (a: string, b: string) => {
    const aLines = a.split("\n");
    const bLines = b.split("\n");
    const maxLen = Math.max(aLines.length, bLines.length);
    return Array.from({ length: maxLen }, (_, i) => {
      const aLine = aLines[i] ?? "";
      const bLine = bLines[i] ?? "";
      if (aLine === bLine) {
        return { type: "same", text: aLine, lineNum: i + 1 };
      }
      return { type: "diff", text: `${aLine} → ${bLine}`, lineNum: i + 1 };
    }).filter((line) => line.type === "diff");
  };

  if (attempts.length === 0) {
    return (
      <div className="flex h-full items-center justify-center px-4 text-center text-xs text-slate-500 dark:text-slate-400">
        No previous attempts. Submit or save code to build history.
      </div>
    );
  }

  return (
    <div className="space-y-3 overflow-auto p-3">
      <p className="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">
        {attempts.length} of {MAX_ATTEMPTS} attempts stored
      </p>

      {attempts.map((attempt) => (
        <div
          key={attempt.id}
          className="rounded-xl border border-slate-200 p-3 dark:border-slate-700"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Clock className="h-3.5 w-3.5 text-slate-400" />
              <span className="text-[11px] text-slate-600 dark:text-slate-300">
                {new Date(attempt.timestamp).toLocaleString()}
              </span>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${badgeColors[attempt.status] ?? badgeColors.run_only}`}
              >
                {attempt.status.replace("_", " ")}
              </span>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => onLoadAttempt(attempt.code, attempt.language)}
                className="rounded-lg bg-indigo-500/10 px-2 py-1 text-[10px] font-semibold text-indigo-700 hover:bg-indigo-500/20 dark:text-indigo-300"
              >
                Load
              </button>
              <button
                type="button"
                onClick={() =>
                  setDiffBase(diffBase?.id === attempt.id ? null : attempt)
                }
                className={`rounded-lg p-1 transition ${
                  diffBase?.id === attempt.id
                    ? "bg-violet-500 text-white"
                    : "text-slate-400 hover:text-violet-500"
                }`}
                aria-label="Set as compare base"
                title="Compare from this attempt"
              >
                <GitCompare className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => handleDownload(attempt)}
                className="rounded-lg p-1 text-slate-400 hover:text-indigo-500"
                aria-label="Download attempt"
              >
                <Download className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => handleDeleteAttempt(attempt.id)}
                className="rounded-lg p-1 text-slate-400 hover:text-rose-500"
                aria-label="Delete attempt"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
          <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
            {attempt.passed}/{attempt.total} cases · {attempt.language} · {attempt.verdictSummary}
          </p>
        </div>
      ))}

      {diffBase && (
        <section className="rounded-xl border border-violet-500/30 bg-violet-500/5 p-3">
          <p className="text-[11px] font-bold text-violet-700 dark:text-violet-300">
            Diff: selected attempt → current code
          </p>
          <div className="mt-2 max-h-48 overflow-auto">
            {renderDiff(diffBase.code, currentCode).length === 0 ? (
              <p className="text-xs text-slate-500">No differences.</p>
            ) : (
              renderDiff(diffBase.code, currentCode).map((line) => (
                <div
                  key={line.lineNum}
                  className="rounded px-2 py-0.5 font-mono text-[11px] text-rose-700 dark:text-rose-300"
                >
                  L{line.lineNum}: {line.text}
                </div>
              ))
            )}
          </div>
          <button
            type="button"
            onClick={() => setDiffBase(null)}
            className="mt-2 text-[10px] text-violet-600 dark:text-violet-300"
          >
            Clear diff
          </button>
        </section>
      )}
    </div>
  );
}
