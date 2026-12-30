/**
 * Pyodide execution tracer.
 *
 * Uses sys.settrace inside Pyodide to capture a fresh step-by-step execution
 * timeline supporting variables, loops, recursion, functions, call stack,
 * stack frames, and multiline stdin simulation.
 * Never silently fails — returns explicit engine, status, and error details.
 */
import type { DebugVisualizeResponse, TraceStep } from "../types/coding";

const PYODIDE_VERSION = "0.26.2";
const PYODIDE_BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;

interface PyodideAPI {
  runPythonAsync: (code: string) => Promise<unknown>;
  runPython: (code: string) => unknown;
  globals: { get: (k: string) => unknown };
  loadPackagesFromImports: (code: string) => Promise<void>;
}

type PyodideLoader = (options: {
  indexURL: string;
  stdout?: (text: string) => void;
  stderr?: (text: string) => void;
}) => Promise<PyodideAPI>;

declare global {
  interface Window {
    loadPyodide?: PyodideLoader;
    __logiclensPyodide?: Promise<PyodideAPI>;
  }
}

function ensurePyodide(): Promise<PyodideAPI> {
  if (window.__logiclensPyodide) {
    return window.__logiclensPyodide;
  }
  const promise = (async () => {
    if (!window.loadPyodide) {
      await new Promise<void>((resolve, reject) => {
        const existing = document.querySelector(
          `script[src^="${PYODIDE_BASE}pyodide.js"]`
        ) as HTMLScriptElement | null;
        if (existing) {
          if (window.loadPyodide) {
            resolve();
            return;
          }
          existing.addEventListener("load", () => resolve());
          existing.addEventListener("error", () =>
            reject(new Error("Pyodide script failed to load from CDN."))
          );
          return;
        }
        const script = document.createElement("script");
        script.src = `${PYODIDE_BASE}pyodide.js`;
        script.async = true;
        script.onload = () => resolve();
        script.onerror = () => reject(new Error("Failed to load Pyodide from CDN."));
        document.head.appendChild(script);
      });
    }
    const loader = window.loadPyodide;
    if (!loader) throw new Error("loadPyodide unavailable after script load.");
    return await loader({ indexURL: PYODIDE_BASE });
  })();
  window.__logiclensPyodide = promise;
  promise.catch(() => {
    window.__logiclensPyodide = undefined;
  });
  return promise;
}

/** Fresh Python tracer script that resets all state on every invocation. */
const TRACER_SETUP = `
import sys, io, json, builtins

_steps = []
_output_lines = []
_err_lines = []
_stack = []
_line_hits = {}
_MAX_STEPS = 600

def _safe_repr(v):
    try:
        s = repr(v)
        return s if len(s) <= 120 else s[:117] + "..."
    except Exception:
        return "<repr error>"

def _snap_locals(frame):
    out = {}
    for k, v in list(frame.f_locals.items()):
        if k.startswith("__") or callable(v) and getattr(v, "__module__", "") == "builtins":
            continue
        if k in ("_steps", "_output_lines", "_err_lines", "_stack", "_line_hits", "_MAX_STEPS",
                 "_USER_CODE", "_USER_STDIN", "_TRACE_RESULT", "_safe_repr", "_snap_locals",
                 "_tracer", "_Cap", "_stdin_buf", "_fake_input", "_saved_stdout",
                 "_saved_stderr", "_saved_stdin", "_saved_input", "_error"):
            continue
        out[str(k)] = _safe_repr(v)
    return out

def _tracer(frame, event, arg):
    if frame.f_code.co_filename != "<user_code>":
        return _tracer
    if len(_steps) >= _MAX_STEPS:
        return None
    fn_name = frame.f_code.co_name
    if fn_name == "<module>":
        fn_name = "main"
    lineno = frame.f_lineno
    hit_key = (id(frame), lineno)
    _line_hits[hit_key] = _line_hits.get(hit_key, 0) + 1
    hit_count = _line_hits[hit_key]
    if event == "call":
        _stack.append(f"{fn_name}() · line {lineno}")
    elif event == "return" and _stack:
        _stack.pop()
    _steps.append({
        "line": lineno,
        "event": event if event in ("line", "call", "return", "exception") else "line",
        "locals": _snap_locals(frame),
        "call_stack": list(_stack),
        "output_delta": None,
        "loop_iteration": hit_count if hit_count > 1 else None,
        "condition_result": None,
    })
    return _tracer

class _Cap:
    def __init__(self, target):
        self._target = target
    def write(self, text):
        if text:
            self._target.append(text)
            stripped = text.rstrip("\\n")
            if stripped and _steps:
                prev = _steps[-1]["output_delta"]
                _steps[-1]["output_delta"] = f"{prev}\\n{stripped}" if prev else stripped
    def flush(self):
        pass

_stdin_buf = io.StringIO(_USER_STDIN)
_saved_stdout = sys.stdout
_saved_stderr = sys.stderr
_saved_stdin = sys.stdin
_saved_input = builtins.input

def _fake_input(prompt=""):
    if prompt:
        sys.stdout.write(str(prompt))
    line = _stdin_buf.readline()
    if line == "":
        raise EOFError("No more input provided in stdin.")
    return line.rstrip("\\r\\n")

sys.stdout = _Cap(_output_lines)
sys.stderr = _Cap(_err_lines)
sys.stdin = _stdin_buf
builtins.input = _fake_input
_error = None
try:
    _compiled = compile(_USER_CODE, "<user_code>", "exec")
    sys.settrace(_tracer)
    exec(_compiled, {"__name__": "__main__"})
except SystemExit:
    pass
except SyntaxError as _e:
    _error = {
        "type": "SyntaxError",
        "line": _e.lineno,
        "message": _e.msg or str(_e),
    }
except BaseException as _e:
    _tb = _e.__traceback__
    _err_line = getattr(_e, "lineno", None)
    while _tb is not None:
        if _tb.tb_frame.f_code.co_filename == "<user_code>":
            _err_line = _tb.tb_lineno
        _tb = _tb.tb_next
    _error = {
        "type": type(_e).__name__,
        "line": _err_line,
        "message": str(_e),
    }
finally:
    sys.settrace(None)
    sys.stdout = _saved_stdout
    sys.stderr = _saved_stderr
    sys.stdin = _saved_stdin
    builtins.input = _saved_input

_TRACE_RESULT = json.dumps({
    "steps": _steps,
    "output": "".join(_output_lines),
    "stderr": "".join(_err_lines),
    "error": _error,
    "truncated": len(_steps) >= _MAX_STEPS,
})
`;

interface PyodideTracePayload {
  steps: Array<{
    line: number;
    event: string;
    locals: Record<string, string>;
    call_stack: string[];
    loop_iteration: number | null;
    condition_result: boolean | null;
    output_delta: string | null;
  }>;
  output: string;
  stderr?: string;
  error: { type: string; line: number | null; message: string } | null;
  truncated?: boolean;
}

const ERROR_HINTS: Record<string, string> = {
  TypeError: "Both operands must be compatible types (e.g. int+int or str+str).",
  IndexError: "Check the last valid index (len−1) before accessing any element.",
  KeyError: "Use .get(key, default) or check membership before dictionary access.",
  NameError: "Define or import the name before its first use; check spelling.",
  AttributeError: "Confirm the object exposes that attribute for its type.",
  ValueError: "Validate the value's shape or range before converting it.",
  IndentationError: "Align the indented line exactly with the surrounding block.",
  SyntaxError: "Compare the statement against Python grammar for that line.",
  ZeroDivisionError: "Guard the divisor against zero before dividing.",
  ImportError: "Verify the module name is spelled correctly and is installed.",
  EOFError: "Your code called input(), but stdin ran out of lines. Provide inputs in the User Input box.",
  RecursionError: "Confirm your recursive function always moves toward a valid base case.",
};

export async function runPyodideTrace(
  code: string,
  stdinText = ""
): Promise<DebugVisualizeResponse> {
  try {
    const pyodide = await ensurePyodide();

    // Always inject fresh code and stdin for every run — never reuse stale globals.
    pyodide.runPython(
      `_USER_CODE = ${JSON.stringify(code)}\n_USER_STDIN = ${JSON.stringify(stdinText)}\n_TRACE_RESULT = None`
    );

    await pyodide.runPythonAsync(TRACER_SETUP);

    const rawResult = pyodide.globals.get("_TRACE_RESULT");
    if (typeof rawResult !== "string") {
      throw new Error("Tracer did not produce a valid JSON trace result.");
    }

    const payload = JSON.parse(rawResult) as PyodideTracePayload;

    const steps: TraceStep[] = payload.steps.slice(0, 600).map((step, index) => ({
      order: index + 1,
      line: step.line ?? 1,
      event: (["line", "call", "return", "exception"].includes(step.event)
        ? step.event
        : "line") as TraceStep["event"],
      locals: step.locals ?? {},
      call_stack: step.call_stack ?? [],
      loop_iteration: step.loop_iteration ?? null,
      condition_result: step.condition_result ?? null,
      output_delta: step.output_delta ?? null,
    }));

    const truncatedNote = payload.truncated ? " (capped at 600 steps)" : "";
    return {
      engine: "pyodide",
      language: "python",
      steps,
      stdout: payload.output ?? "",
      stderr: payload.stderr ?? (payload.error ? `${payload.error.type}: ${payload.error.message}` : ""),
      status: payload.error ? "runtime_error" : null,
      error: payload.error
        ? {
            type: payload.error.type,
            line: payload.error.line,
            message: payload.error.message,
            expected: null,
            actual: null,
            hint:
              ERROR_HINTS[payload.error.type] ??
              "Re-run Analyze Code, then inspect the failing line.",
          }
        : null,
      note: `Real in-browser trace via Pyodide ${PYODIDE_VERSION} — ${steps.length} step(s) captured${truncatedNote}.`,
    };
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    return {
      engine: "simulated",
      language: "python",
      steps: [],
      stdout: "",
      stderr: message,
      status: "runtime_error",
      error: {
        type: "VisualizerError",
        line: null,
        message,
        expected: null,
        actual: null,
        hint: "Check your internet connection (Pyodide loads from CDN) or retry Visualization.",
      },
      note: `Pyodide tracer failed: ${message}`,
    };
  }
}

/**
 * Run Python code with Pyodide and return stdout/stderr/error as JSON (no raw PyProxy leak).
 */
export async function runPyodideQuick(
  code: string,
  stdinText = ""
): Promise<{
  stdout: string;
  stderr: string;
  error: { type: string; message: string } | null;
}> {
  try {
    const pyodide = await ensurePyodide();
    pyodide.runPython(
      `_USER_CODE = ${JSON.stringify(code)}\n_USER_STDIN = ${JSON.stringify(stdinText)}`
    );

    await pyodide.runPythonAsync(`
import sys as _sys, io as _io, json as _json, builtins as _builtins
_buf_out = _io.StringIO()
_buf_err = _io.StringIO()
_buf_in = _io.StringIO(_USER_STDIN)
_saved_out, _saved_err, _saved_in, _saved_input = _sys.stdout, _sys.stderr, _sys.stdin, _builtins.input
def _q_input(prompt=""):
    if prompt:
        _buf_out.write(str(prompt))
    line = _buf_in.readline()
    if line == "":
        raise EOFError("No more input provided in stdin.")
    return line.rstrip("\\r\\n")
_sys.stdout = _buf_out
_sys.stderr = _buf_err
_sys.stdin = _buf_in
_builtins.input = _q_input
_run_error = None
try:
    exec(compile(_USER_CODE, "<run>", "exec"), {"__name__": "__main__"})
except SystemExit:
    pass
except BaseException as _e:
    _run_error = {"type": type(_e).__name__, "message": str(_e)}
finally:
    _sys.stdout = _saved_out
    _sys.stderr = _saved_err
    _sys.stdin = _saved_in
    _builtins.input = _saved_input
_QUICK_RESULT = _json.dumps({
    "stdout": _buf_out.getvalue(),
    "stderr": _buf_err.getvalue(),
    "error": _run_error,
})
`);

    const raw = pyodide.globals.get("_QUICK_RESULT");
    if (typeof raw !== "string") {
      throw new Error("Quick run produced no result.");
    }
    const parsed = JSON.parse(raw) as {
      stdout: string;
      stderr: string;
      error: { type: string; message: string } | null;
    };
    return {
      stdout: (parsed.stdout ?? "").trimEnd(),
      stderr: (parsed.stderr ?? "").trimEnd(),
      error: parsed.error ?? null,
    };
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    return {
      stdout: "",
      stderr: msg,
      error: { type: "PyodideError", message: msg },
    };
  }
}
