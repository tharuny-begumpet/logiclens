import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

interface SplitPaneProps {
  left: ReactNode;
  right: ReactNode;
  storageKey: string;
  initialLeftPercent?: number;
  minLeftPercent?: number;
  maxLeftPercent?: number;
}

/**
 * Lightweight draggable horizontal splitter with persisted sizing.
 * No external dependencies; double-click resets to the initial ratio.
 */
export function SplitPane({
  left,
  right,
  storageKey,
  initialLeftPercent = 55,
  minLeftPercent = 25,
  maxLeftPercent = 80,
}: SplitPaneProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [leftPercent, setLeftPercent] = useState<number>(() => {
    const stored = window.localStorage.getItem(storageKey);
    const parsed = stored ? Number(stored) : NaN;
    return Number.isFinite(parsed) ? parsed : initialLeftPercent;
  });
  const dragging = useRef(false);

  useEffect(() => {
    window.localStorage.setItem(storageKey, String(leftPercent));
  }, [leftPercent, storageKey]);

  const applyFromClientX = useCallback(
    (clientX: number) => {
      const container = containerRef.current;
      if (!container) return;
      const rect = container.getBoundingClientRect();
      const ratio = ((clientX - rect.left) / rect.width) * 100;
      setLeftPercent(Math.min(maxLeftPercent, Math.max(minLeftPercent, ratio)));
    },
    [maxLeftPercent, minLeftPercent]
  );

  useEffect(() => {
    function handleMove(event: MouseEvent) {
      if (!dragging.current) return;
      event.preventDefault();
      applyFromClientX(event.clientX);
    }
    function handleUp() {
      dragging.current = false;
    }
    window.addEventListener("mousemove", handleMove);
    window.addEventListener("mouseup", handleUp);
    return () => {
      window.removeEventListener("mousemove", handleMove);
      window.removeEventListener("mouseup", handleUp);
    };
  }, [applyFromClientX]);

  return (
    <div ref={containerRef} className="flex min-h-0 flex-1">
      <div className="min-w-0 overflow-auto" style={{ width: `${leftPercent}%` }}>
        {left}
      </div>
      <div
        role="separator"
        aria-orientation="vertical"
        tabIndex={0}
        onMouseDown={() => {
          dragging.current = true;
        }}
        onDoubleClick={() => setLeftPercent(initialLeftPercent)}
        onKeyDown={(event) => {
          if (event.key === "ArrowLeft") {
            setLeftPercent((current) => Math.max(minLeftPercent, current - 3));
          }
          if (event.key === "ArrowRight") {
            setLeftPercent((current) => Math.min(maxLeftPercent, current + 3));
          }
        }}
        className="w-1.5 shrink-0 cursor-col-resize bg-slate-200 transition hover:bg-indigo-400 dark:bg-slate-700"
      />
      <div className="min-w-0 flex-1 overflow-auto">{right}</div>
    </div>
  );
}
