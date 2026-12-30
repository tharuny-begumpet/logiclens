import { useState } from "react";
import { MessageCircle, Send, ChevronDown, ChevronUp, Lightbulb } from "lucide-react";
import { extractApiError } from "../../api/client";
import { sendCoachMessage } from "../../api/workspace";
import { ConceptVisualizer } from "../viz/ConceptVisualizer";
import type { WorkspaceSessionResponse } from "../../types/workspace";

interface CoachPanelProps {
  session: WorkspaceSessionResponse;
}

interface CoachMessage {
  role: "user" | "coach";
  text: string;
}

export function CoachPanel({ session }: CoachPanelProps) {
  const [open, setOpen] = useState(true);
  const [messages, setMessages] = useState<CoachMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSend() {
    const trimmed = input.trim();
    if (!trimmed) return;
    setError(null);
    setMessages((current) => [...current, { role: "user", text: trimmed }]);
    setInput("");
    setBusy(true);
    try {
      const response = await sendCoachMessage(session.problem.id, { message: trimmed });
      setMessages((current) => [...current, { role: "coach", text: response.reply }]);
    } catch (err) {
      setError(extractApiError(err, "Coach unavailable."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <aside className="rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        className="flex w-full items-center justify-between gap-2 px-4 py-3"
        aria-expanded={open}
      >
        <span className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
          <MessageCircle className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
          AI Logic Coach · {session.persona.replace("_", " ")}
        </span>
        {open ? (
          <ChevronUp className="h-4 w-4 text-slate-400" />
        ) : (
          <ChevronDown className="h-4 w-4 text-slate-400" />
        )}
      </button>

      {open && (
        <div className="space-y-3 border-t border-slate-200 px-4 py-3 dark:border-slate-800">
          <p className="flex items-center gap-1.5 text-[11px] font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            <Lightbulb className="h-3.5 w-3.5 text-amber-500" />
            Hints used: {session.hints_used}
          </p>

          <div className="max-h-64 space-y-2 overflow-y-auto">
            {messages.length === 0 && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Ask for a nudge at any stage — the coach never reveals solution code.
              </p>
            )}
            {messages.map((message, index) => (
              <p
                key={index}
                className={`rounded-xl px-3 py-2 text-xs ${
                  message.role === "user"
                    ? "ml-6 bg-indigo-500/10 text-indigo-800 dark:text-indigo-200"
                    : "mr-6 bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
                }`}
              >
                {message.text}
              </p>
            ))}
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-700 dark:text-rose-300">
              {error}
            </p>
          )}

          <div className="flex items-center gap-2">
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  void handleSend();
                }
              }}
              placeholder="Ask a Socratic question..."
              className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            />
            <button
              type="button"
              onClick={() => void handleSend()}
              disabled={busy}
              aria-label="Send coach message"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-500 text-white transition hover:bg-indigo-400 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>

          <ConceptVisualizer
            hintText={`${session.problem.pattern_category} ${session.problem.topic} ${session.problem.title}`}
            compact
            label="Coach Visual Aid"
          />
        </div>
      )}
    </aside>
  );
}
