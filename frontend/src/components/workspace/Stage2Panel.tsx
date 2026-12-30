import { useState } from "react";
import type { CSSProperties } from "react";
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
import { GripVertical, ListOrdered, Plus, Send, Trash2 } from "lucide-react";
import { extractApiError } from "../../api/client";
import { submitStage2 } from "../../api/workspace";
import {
  COMPLEXITY_OPTIONS,
  type Stage2ValidationResponse,
  type WorkspaceSessionResponse,
} from "../../types/workspace";

interface Stage2PanelProps {
  session: WorkspaceSessionResponse;
  onSessionChanged: () => void;
}

interface StepRowProps {
  id: string;
  value: string;
  onChange: (value: string) => void;
  onRemove: () => void;
}

function StepRow({ id, value, onChange, onRemove }: StepRowProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id,
  });
  const style: CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.7 : 1,
  };
  return (
    <li
      ref={setNodeRef}
      style={style}
      className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-2 dark:border-slate-700 dark:bg-slate-900"
    >
      <button
        type="button"
        aria-label="Reorder step"
        className="cursor-grab text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
        {...attributes}
        {...listeners}
      >
        <GripVertical className="h-4 w-4" />
      </button>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Describe this algorithm step"
        className="flex-1 rounded-lg border border-transparent bg-transparent px-2 py-1 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:text-slate-200"
      />
      <button
        type="button"
        onClick={onRemove}
        aria-label="Remove step"
        className="rounded-lg p-1 text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-500"
      >
        <Trash2 className="h-4 w-4" />
      </button>
    </li>
  );
}

const selectClass =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200";

export function Stage2Panel({ session, onSessionChanged }: Stage2PanelProps) {
  const [steps, setSteps] = useState<string[]>(
    session.algorithm_steps && session.algorithm_steps.length > 0
      ? session.algorithm_steps
      : [""]
  );
  const [pseudocode, setPseudocode] = useState(session.pseudocode ?? "");
  const [timeComplexity, setTimeComplexity] = useState(session.time_complexity ?? "");
  const [spaceComplexity, setSpaceComplexity] = useState(session.space_complexity ?? "");
  const [validation, setValidation] = useState<Stage2ValidationResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  );

  function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      setSteps((current) => {
        const oldIndex = current.findIndex((_, index) => `step-${index}` === active.id);
        const newIndex = current.findIndex((_, index) => `step-${index}` === over.id);
        if (oldIndex < 0 || newIndex < 0) {
          return current;
        }
        return arrayMove(current, oldIndex, newIndex);
      });
    }
  }

  async function handleSubmit() {
    setError(null);
    setBusy(true);
    try {
      const response = await submitStage2(session.problem.id, {
        algorithm_steps: steps,
        pseudocode,
        time_complexity: timeComplexity,
        space_complexity: spaceComplexity,
      });
      setValidation(response);
      onSessionChanged();
    } catch (err) {
      setError(extractApiError(err, "Failed to submit Stage 2."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 dark:shadow-none">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <ListOrdered className="h-4 w-4 text-indigo-500 dark:text-indigo-300" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Stage 2 — Algorithm Builder
          </h2>
        </div>
        <button
          type="button"
          onClick={() => setSteps((current) => [...current, ""])}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          <Plus className="h-3.5 w-3.5" />
          Add step
        </button>
      </div>

      <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <SortableContext items={steps.map((_, index) => `step-${index}`)} strategy={verticalListSortingStrategy}>
          <ul className="space-y-2">
            {steps.map((step, index) => (
              <StepRow
                key={`step-${index}`}
                id={`step-${index}`}
                value={step}
                onChange={(value) =>
                  setSteps((current) => current.map((item, i) => (i === index ? value : item)))
                }
                onRemove={() =>
                  setSteps((current) =>
                    current.length <= 1 ? [""] : current.filter((_, i) => i !== index)
                  )
                }
              />
            ))}
          </ul>
        </SortableContext>
      </DndContext>

      <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
        Pseudocode
        <textarea
          value={pseudocode}
          onChange={(event) => setPseudocode(event.target.value)}
          rows={5}
          placeholder="for each value: ...&#10;update aggregate ...&#10;return result"
          className="w-full rounded-xl border border-slate-200 bg-white p-3 font-mono text-sm text-slate-700 focus:border-indigo-400 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        />
      </label>

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          Time Complexity
          <select
            value={timeComplexity}
            onChange={(event) => setTimeComplexity(event.target.value)}
            className={selectClass}
          >
            <option value="">Select</option>
            {COMPLEXITY_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
          Space Complexity
          <select
            value={spaceComplexity}
            onChange={(event) => setSpaceComplexity(event.target.value)}
            className={selectClass}
          >
            <option value="">Select</option>
            {COMPLEXITY_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-rose-500/10 px-3 py-2 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </p>
      )}

      <button
        type="button"
        onClick={() => void handleSubmit()}
        disabled={busy}
        className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
      >
        <Send className="h-4 w-4" />
        {busy ? "Validating..." : "Submit Algorithm"}
      </button>

      {validation && (
        <article
          className={`rounded-xl border p-4 ${
            validation.valid
              ? "border-emerald-500/30 bg-emerald-500/5"
              : "border-amber-500/30 bg-amber-500/5"
          }`}
        >
          <p className="text-sm font-semibold text-slate-900 dark:text-white">
            {validation.valid ? "Algorithm accepted — coding stage unlocked" : "Issues to fix"}
          </p>
          {validation.issues.length > 0 && (
            <ul className="mt-2 list-inside list-disc text-sm text-amber-700 dark:text-amber-300">
              {validation.issues.map((issue) => (
                <li key={issue}>{issue}</li>
              ))}
            </ul>
          )}
          <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">{validation.feedback}</p>
        </article>
      )}
    </section>
  );
}
