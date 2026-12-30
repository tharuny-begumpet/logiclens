/**
 * Central hook that persists all workspace UI state to localStorage.
 *
 * Stored keys (all prefixed with "logiclens.ws"):
 *   .lastProblemId     – ID of the last opened problem
 *   .code.{id}         – per-problem code draft
 *   .lang.{id}         – per-problem language
 *   .cursorLine.{id}   – per-problem last cursor line
 *   .rightTab          – active right-panel tab
 *   .sideTab           – active sidebar tab
 *   .theme             – theme override (inherits from ThemeContext)
 *   .split.left        – left panel width percent
 *   .split.inner       – inner right-panel split percent
 *   .fontSize          – Monaco font size
 *   .wordWrap          – Monaco word-wrap toggle
 *   .minimap           – Monaco minimap toggle
 */
export const WS_KEYS = {
  lastProblemId: "logiclens.ws.lastProblemId",
  code: (id: number | string) => `logiclens.ws.code.${id}`,
  lang: (id: number | string) => `logiclens.ws.lang.${id}`,
  cursorLine: (id: number | string) => `logiclens.ws.cursorLine.${id}`,
  rightTab: "logiclens.ws.rightTab",
  sideTab: "logiclens.ws.sideTab",
  splitLeft: "logiclens.ws.split.left",
  splitInner: "logiclens.ws.split.inner",
  fontSize: "logiclens.ws.fontSize",
  wordWrap: "logiclens.ws.wordWrap",
  minimap: "logiclens.ws.minimap",
} as const;

export function readLS<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (raw === null) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

export function writeLS(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // quota exceeded — silent
  }
}
