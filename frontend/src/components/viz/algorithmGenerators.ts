import type { VizConceptId, VizConceptMeta, VizFrame, VizGraphEdge, VizGraphNode, VizScenario } from "./types";

export const VIZ_CONCEPTS: ReadonlyArray<VizConceptMeta> = [
  { id: "memory", label: "Variables & Memory", category: "Foundations", timeComplexity: "O(1)", spaceComplexity: "O(1)", summary: "Watch variables allocate slots, update values, and share object references." },
  { id: "loops", label: "Loop Iterations", category: "Foundations", timeComplexity: "O(n)", spaceComplexity: "O(1)", summary: "Animate every iteration, condition check, and accumulator update." },
  { id: "recursion", label: "Recursion Call Stack", category: "Foundations", timeComplexity: "O(n)", spaceComplexity: "O(n)", summary: "See stack frames push downward to the base case and unwind with return values." },
  { id: "array_pointers", label: "Arrays & Two Pointers", category: "Linear", timeComplexity: "O(n)", spaceComplexity: "O(1)", summary: "Move left and right pointers inward while tracking sums and indices." },
  { id: "stack", label: "Stack (LIFO)", category: "Linear", timeComplexity: "O(1)", spaceComplexity: "O(n)", summary: "Push and pop elements from the top of the stack in last-in, first-out order." },
  { id: "queue", label: "Queue (FIFO)", category: "Linear", timeComplexity: "O(1)", spaceComplexity: "O(n)", summary: "Enqueue at the back and dequeue from the front in first-in, first-out order." },
  { id: "linear_search", label: "Linear Search", category: "Algorithms", timeComplexity: "O(n)", spaceComplexity: "O(1)", summary: "Scan element by element until the target is located or the array ends." },
  { id: "binary_search", label: "Binary Search", category: "Algorithms", timeComplexity: "O(log n)", spaceComplexity: "O(1)", summary: "Halve the sorted search range with animated low, mid, and high pointers." },
  { id: "bubble_sort", label: "Bubble Sort", category: "Algorithms", timeComplexity: "O(n²)", spaceComplexity: "O(1)", summary: "Compare adjacent bars and swap out-of-order pairs until sorted." },
  { id: "insertion_sort", label: "Insertion Sort", category: "Algorithms", timeComplexity: "O(n²)", spaceComplexity: "O(1)", summary: "Insert each element into its proper position inside the sorted prefix." },
  { id: "tree_traversal", label: "Tree Traversal (DFS)", category: "Non-Linear", timeComplexity: "O(n)", spaceComplexity: "O(h)", summary: "Visit binary tree nodes in preorder while animating the recursion stack." },
  { id: "graph_bfs", label: "Graph BFS", category: "Non-Linear", timeComplexity: "O(V + E)", spaceComplexity: "O(V)", summary: "Explore graph layers breadth-first using a live frontier queue." },
  { id: "graph_dfs", label: "Graph DFS", category: "Non-Linear", timeComplexity: "O(V + E)", spaceComplexity: "O(V)", summary: "Dive deep through connected vertices using a live call stack." },
  { id: "dp_fibonacci", label: "DP Table (Fibonacci)", category: "DP", timeComplexity: "O(n)", spaceComplexity: "O(n)", summary: "Fill a bottom-up memo table without repeating overlapping subproblems." },
];

/** Automatically pick the best visual concept from code, pattern, or AI text. */
export function detectVizConcept(hintText: string): VizConceptId {
  const lower = (hintText || "").toLowerCase();
  if (/dynamic|dp|memo|tabulat|knapsack|fibonacci/.test(lower)) return "dp_fibonacci";
  if (/bfs|breadth/.test(lower)) return "graph_bfs";
  if (/graph/.test(lower)) return "graph_dfs";
  if (/tree|bst|inorder|preorder|postorder|binary tree/.test(lower)) return "tree_traversal";
  if (/binary\s*search|\bmid\b|\blow\b.*\bhigh\b/.test(lower)) return "binary_search";
  if (/insertion/.test(lower)) return "insertion_sort";
  if (/sort|bubble|swap/.test(lower)) return "bubble_sort";
  if (/search|linear|find/.test(lower)) return "linear_search";
  if (/queue|deque|fifo|popleft/.test(lower)) return "queue";
  if (/stack|lifo|\.pop\(/.test(lower)) return "stack";
  if (/recurs|factorial|base case/.test(lower)) return "recursion";
  if (/two\s*pointer|sliding\s*window|window|left.*right/.test(lower)) return "array_pointers";
  if (/for\s+|while\s+|loop|iterat/.test(lower)) return "loops";
  return "memory";
}

function makeBubbleSort(inputArr: number[]): VizScenario {
  const arr = [...inputArr];
  const frames: VizFrame[] = [];
  const sorted: number[] = [];
  let step = 0;

  frames.push({
    step: step++,
    line: 1,
    caption: `Start with array [${arr.join(", ")}]. Repeatedly compare adjacent pairs.`,
    actionTag: "INIT",
    variables: [{ name: "n", value: String(arr.length), address: "0x100", type: "int" }],
    array: [...arr],
    sorted: [],
    output: "",
  });

  for (let i = 0; i < arr.length; i++) {
    for (let j = 0; j < arr.length - i - 1; j++) {
      frames.push({
        step: step++,
        line: 3,
        caption: `Compare arr[${j}] = ${arr[j]} and arr[${j + 1}] = ${arr[j + 1]}.`,
        actionTag: "COMPARE",
        variables: [
          { name: "i", value: String(i), address: "0x104", type: "int" },
          { name: "j", value: String(j), address: "0x108", type: "int" },
        ],
        array: [...arr],
        comparing: [j, j + 1],
        sorted: [...sorted],
        condition: { expr: `${arr[j]} > ${arr[j + 1]}`, result: arr[j] > arr[j + 1] },
      });
      if (arr[j] > arr[j + 1]) {
        [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
        frames.push({
          step: step++,
          line: 4,
          caption: `Swap positions ${j} and ${j + 1} → [${arr.join(", ")}].`,
          actionTag: "SWAP",
          variables: [
            { name: "i", value: String(i), address: "0x104", type: "int" },
            { name: "j", value: String(j), address: "0x108", type: "int" },
            { name: "swapped", value: "True", address: "0x10C", type: "bool", changed: true },
          ],
          array: [...arr],
          swapping: [j, j + 1],
          sorted: [...sorted],
        });
      }
    }
    sorted.unshift(arr.length - i - 1);
  }

  frames.push({
    step: step++,
    line: 5,
    caption: `Sorted! Final array: [${arr.join(", ")}].`,
    actionTag: "DONE",
    variables: [{ name: "result", value: `[${arr.join(", ")}]`, address: "0x110", type: "list", changed: true }],
    array: [...arr],
    sorted: arr.map((_, idx) => idx),
    output: `[${arr.join(", ")}]`,
  });

  return {
    id: "bubble_sort",
    title: "Bubble Sort",
    category: "Algorithms",
    summary: "Each pass bubbles the largest unsorted value to the end via adjacent swaps.",
    timeComplexity: "O(n²)",
    spaceComplexity: "O(1)",
    code: [
      "def bubble_sort(arr):",
      "    for i in range(len(arr)):",
      "        for j in range(len(arr) - i - 1):",
      "            if arr[j] > arr[j + 1]: arr[j], arr[j+1] = arr[j+1], arr[j]",
      "    return arr",
    ],
    frames,
  };
}

function makeInsertionSort(inputArr: number[]): VizScenario {
  const arr = [...inputArr];
  const frames: VizFrame[] = [];
  let step = 0;
  frames.push({
    step: step++,
    line: 1,
    caption: `Begin with element 0 sorted: [${arr[0]}].`,
    actionTag: "INIT",
    variables: [{ name: "n", value: String(arr.length), address: "0x200", type: "int" }],
    array: [...arr],
    sorted: [0],
  });

  for (let i = 1; i < arr.length; i++) {
    const key = arr[i];
    let j = i - 1;
    frames.push({
      step: step++,
      line: 2,
      caption: `Pick key = ${key} at index ${i} to insert into sorted prefix.`,
      actionTag: "KEY",
      variables: [
        { name: "i", value: String(i), address: "0x204", type: "int", changed: true },
        { name: "key", value: String(key), address: "0x208", type: "int", changed: true },
      ],
      array: [...arr],
      pointers: [{ index: i, label: "key", color: "#a855f7" }],
      sorted: Array.from({ length: i }, (_, idx) => idx),
    });
    while (j >= 0 && arr[j] > key) {
      arr[j + 1] = arr[j];
      frames.push({
        step: step++,
        line: 4,
        caption: `Shift ${arr[j]} right to index ${j + 1}.`,
        actionTag: "SHIFT",
        variables: [
          { name: "j", value: String(j), address: "0x20C", type: "int", changed: true },
          { name: "key", value: String(key), address: "0x208", type: "int" },
        ],
        array: [...arr],
        swapping: [j, j + 1],
        sorted: Array.from({ length: i }, (_, idx) => idx),
      });
      j--;
    }
    arr[j + 1] = key;
    frames.push({
      step: step++,
      line: 5,
      caption: `Place key ${key} at index ${j + 1}.`,
      actionTag: "INSERT",
      variables: [{ name: "placed_at", value: String(j + 1), address: "0x210", type: "int", changed: true }],
      array: [...arr],
      foundIndex: j + 1,
      sorted: Array.from({ length: i + 1 }, (_, idx) => idx),
    });
  }

  return {
    id: "insertion_sort",
    title: "Insertion Sort",
    category: "Algorithms",
    summary: "Grows a sorted prefix one element at a time by shifting larger values right.",
    timeComplexity: "O(n²)",
    spaceComplexity: "O(1)",
    code: [
      "def insertion_sort(arr):",
      "    for i in range(1, len(arr)):",
      "        key, j = arr[i], i - 1",
      "        while j >= 0 and arr[j] > key: arr[j + 1] = arr[j]; j -= 1",
      "        arr[j + 1] = key",
    ],
    frames,
  };
}

function makeBinarySearch(inputArr: number[], target: number): VizScenario {
  const arr = [...inputArr].sort((a, b) => a - b);
  const frames: VizFrame[] = [];
  let low = 0;
  let high = arr.length - 1;
  let step = 0;
  let found: number | null = null;

  while (low <= high) {
    const mid = Math.floor((low + high) / 2);
    const val = arr[mid];
    frames.push({
      step: step++,
      line: 3,
      caption: `Check middle index ${mid} (value ${val}) against target ${target}.`,
      actionTag: "MID",
      variables: [
        { name: "low", value: String(low), address: "0x300", type: "int" },
        { name: "mid", value: String(mid), address: "0x304", type: "int", changed: true },
        { name: "high", value: String(high), address: "0x308", type: "int" },
        { name: "target", value: String(target), address: "0x30C", type: "int" },
      ],
      array: [...arr],
      pointers: [
        { index: low, label: "L", color: "#38bdf8" },
        { index: mid, label: "M", color: "#a855f7" },
        { index: high, label: "H", color: "#f59e0b" },
      ],
      comparing: [mid],
      condition: { expr: `${val} == ${target}`, result: val === target },
    });
    if (val === target) {
      found = mid;
      frames.push({
        step: step++,
        line: 4,
        caption: `Found target ${target} at index ${mid} in ${step} check(s)!`,
        actionTag: "FOUND",
        variables: [{ name: "result", value: String(mid), address: "0x310", type: "int", changed: true }],
        array: [...arr],
        foundIndex: mid,
        output: String(mid),
      });
      break;
    }
    if (val < target) {
      low = mid + 1;
    } else {
      high = mid - 1;
    }
  }

  if (found === null) {
    frames.push({
      step: step++,
      line: 5,
      caption: `Target ${target} is not in the array — return -1.`,
      actionTag: "MISS",
      variables: [{ name: "result", value: "-1", address: "0x310", type: "int", changed: true }],
      array: [...arr],
      output: "-1",
    });
  }

  return {
    id: "binary_search",
    title: "Binary Search",
    category: "Algorithms",
    summary: "Discards half the remaining sorted search space on every comparison.",
    timeComplexity: "O(log n)",
    spaceComplexity: "O(1)",
    code: [
      "def binary_search(arr, target):",
      "    low, high = 0, len(arr) - 1",
      "    while low <= high: mid = (low + high) // 2",
      "        if arr[mid] == target: return mid",
      "    return -1",
    ],
    frames,
  };
}

function makeLinearSearch(inputArr: number[], target: number): VizScenario {
  const arr = [...inputArr];
  const frames: VizFrame[] = [];
  let found: number | null = null;
  for (let i = 0; i < arr.length; i++) {
    const match = arr[i] === target;
    frames.push({
      step: i,
      line: 2,
      caption: match
        ? `Index ${i} holds ${arr[i]} — target matched!`
        : `Compare arr[${i}] = ${arr[i]} with ${target} (no match).`,
      actionTag: match ? "FOUND" : "SCAN",
      variables: [
        { name: "i", value: String(i), address: "0x320", type: "int", changed: true },
        { name: "target", value: String(target), address: "0x324", type: "int" },
      ],
      array: [...arr],
      pointers: [{ index: i, label: "i", color: match ? "#10b981" : "#6366f1" }],
      comparing: [i],
      foundIndex: match ? i : null,
      condition: { expr: `${arr[i]} == ${target}`, result: match },
      output: match ? String(i) : "",
    });
    if (match) {
      found = i;
      break;
    }
  }
  if (found === null) {
    frames.push({
      step: frames.length,
      line: 4,
      caption: `Scanned all elements; ${target} not found → return -1.`,
      actionTag: "MISS",
      variables: [{ name: "result", value: "-1", address: "0x328", type: "int", changed: true }],
      array: [...arr],
      output: "-1",
    });
  }
  return {
    id: "linear_search",
    title: "Linear Search",
    category: "Algorithms",
    summary: "Checks each index sequentially from left to right.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(1)",
    code: [
      "def linear_search(arr, target):",
      "    for i, val in enumerate(arr):",
      "        if val == target: return i",
      "    return -1",
    ],
    frames,
  };
}

function makeTwoPointers(inputArr: number[], target: number): VizScenario {
  const arr = [...inputArr].sort((a, b) => a - b);
  const frames: VizFrame[] = [];
  let l = 0;
  let r = arr.length - 1;
  let step = 0;
  while (l < r) {
    const sum = arr[l] + arr[r];
    const match = sum === target;
    frames.push({
      step: step++,
      line: 3,
      caption: `Sum arr[${l}](${arr[l]}) + arr[${r}](${arr[r]}) = ${sum} vs target ${target}.`,
      actionTag: match ? "MATCH" : sum < target ? "MOVE L→" : "←MOVE R",
      variables: [
        { name: "left", value: String(l), address: "0x400", type: "int", changed: true },
        { name: "right", value: String(r), address: "0x404", type: "int", changed: true },
        { name: "sum", value: String(sum), address: "0x408", type: "int", changed: true },
      ],
      array: [...arr],
      pointers: [
        { index: l, label: "L", color: "#38bdf8" },
        { index: r, label: "R", color: "#f59e0b" },
      ],
      comparing: [l, r],
      foundIndex: match ? l : null,
      output: match ? `(${arr[l]}, ${arr[r]})` : "",
    });
    if (match) break;
    if (sum < target) l++;
    else r--;
  }
  if (frames.length === 0 || frames[frames.length - 1].actionTag !== "MATCH") {
    frames.push({
      step: step++,
      line: 5,
      caption: "Pointers met — no pair sums to target.",
      actionTag: "DONE",
      variables: [{ name: "result", value: "None", address: "0x40C", type: "NoneType", changed: true }],
      array: [...arr],
      output: "None",
    });
  }
  return {
    id: "array_pointers",
    title: "Arrays & Two Pointers",
    category: "Linear",
    summary: "Moves left/right pointers inward on a sorted array to find a target pair in linear time.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(1)",
    code: [
      "def two_sum_sorted(arr, target):",
      "    l, r = 0, len(arr) - 1",
      "    while l < r: s = arr[l] + arr[r]",
      "        if s == target: return (arr[l], arr[r])",
      "    return None",
    ],
    frames,
  };
}

function makeRecursion(n: number): VizScenario {
  const clamped = Math.max(1, Math.min(6, n));
  const frames: VizFrame[] = [];
  const stack: string[] = [];
  let step = 0;

  function fact(k: number): number {
    stack.push(`factorial(${k})`);
    frames.push({
      step: step++,
      line: 1,
      caption: k === 1 ? "Reached base case factorial(1) = 1!" : `Push frame factorial(${k}) onto call stack.`,
      actionTag: k === 1 ? "BASE" : "PUSH",
      variables: [{ name: "n", value: String(k), address: `0x50${k}`, type: "int", changed: true }],
      callStack: [...stack],
      condition: { expr: `${k} <= 1`, result: k <= 1 },
    });
    const res = k <= 1 ? 1 : k * fact(k - 1);
    frames.push({
      step: step++,
      line: 3,
      caption: `Unwind factorial(${k}) → returns ${res}.`,
      actionTag: "RETURN",
      variables: [
        { name: "n", value: String(k), address: `0x50${k}`, type: "int" },
        { name: "return_val", value: String(res), address: `0x58${k}`, type: "int", changed: true },
      ],
      callStack: [...stack],
      output: k === clamped ? String(res) : "",
    });
    stack.pop();
    return res;
  }

  fact(clamped);

  return {
    id: "recursion",
    title: "Recursion Call Stack",
    category: "Foundations",
    summary: "Visualizes stack frames growing toward the base case and unwinding with multiplied return values.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(n)",
    code: [
      "def factorial(n):",
      "    if n <= 1: return 1",
      "    return n * factorial(n - 1)",
    ],
    frames,
  };
}

function makeStackQueue(kind: "stack" | "queue", values: string[]): VizScenario {
  const items: string[] = [];
  const frames: VizFrame[] = [];
  let step = 0;

  values.forEach((v) => {
    items.push(v);
    frames.push({
      step: step++,
      line: 2,
      caption: kind === "stack" ? `push("${v}") onto the TOP.` : `enqueue("${v}") at the BACK.`,
      actionTag: kind === "stack" ? "PUSH" : "ENQUEUE",
      variables: [{ name: "size", value: String(items.length), address: "0x600", type: "int", changed: true }],
      stack: kind === "stack" ? [...items] : undefined,
      queue: kind === "queue" ? [...items] : undefined,
    });
  });

  if (items.length > 0) {
    const removed = kind === "stack" ? items.pop() : items.shift();
    frames.push({
      step: step++,
      line: 3,
      caption: kind === "stack" ? `pop() removes "${removed}" from TOP (LIFO).` : `dequeue() removes "${removed}" from FRONT (FIFO).`,
      actionTag: kind === "stack" ? "POP" : "DEQUEUE",
      variables: [
        { name: "removed", value: `"${removed}"`, address: "0x604", type: "str", changed: true },
        { name: "size", value: String(items.length), address: "0x600", type: "int", changed: true },
      ],
      stack: kind === "stack" ? [...items] : undefined,
      queue: kind === "queue" ? [...items] : undefined,
      output: String(removed),
    });
  }

  return {
    id: kind,
    title: kind === "stack" ? "Stack (LIFO)" : "Queue (FIFO)",
    category: "Linear",
    summary:
      kind === "stack"
        ? "Last item pushed is the first item popped — ideal for undo history and DFS."
        : "First item enqueued is the first item dequeued — ideal for scheduling and BFS.",
    timeComplexity: "O(1)",
    spaceComplexity: "O(n)",
    code:
      kind === "stack"
        ? ["stack = []", "for item in items: stack.append(item)", "top = stack.pop()"]
        : ["from collections import deque; q = deque()", "for item in items: q.append(item)", "front = q.popleft()"],
    frames,
  };
}

function makeTreeTraversal(): VizScenario {
  const baseNodes: VizGraphNode[] = [
    { id: "A", label: "8", x: 180, y: 36, state: "default" },
    { id: "B", label: "4", x: 100, y: 102, state: "default" },
    { id: "C", label: "12", x: 260, y: 102, state: "default" },
    { id: "D", label: "2", x: 58, y: 168, state: "default" },
    { id: "E", label: "6", x: 142, y: 168, state: "default" },
    { id: "F", label: "10", x: 218, y: 168, state: "default" },
    { id: "G", label: "14", x: 302, y: 168, state: "default" },
  ];
  const edges: VizGraphEdge[] = [
    { from: "A", to: "B" },
    { from: "A", to: "C" },
    { from: "B", to: "D" },
    { from: "B", to: "E" },
    { from: "C", to: "F" },
    { from: "C", to: "G" },
  ];
  const order = ["A", "B", "D", "E", "C", "F", "G"];
  const visited = new Set<string>();
  const out: string[] = [];
  const frames: VizFrame[] = order.map((nodeId, idx) => {
    const node = baseNodes.find((n) => n.id === nodeId)!;
    visited.add(nodeId);
    out.push(node.label);
    return {
      step: idx,
      line: 2,
      caption: `Preorder visit node ${node.label} (Root → Left → Right).`,
      actionTag: "VISIT",
      variables: [
        { name: "node", value: node.label, address: `0x70${idx}`, type: "TreeNode", changed: true },
        { name: "visited", value: String(visited.size), address: "0x720", type: "int", changed: true },
      ],
      callStack: order.slice(0, idx + 1).slice(-3).map((id) => `dfs(${baseNodes.find((n) => n.id === id)!.label})`),
      nodes: baseNodes.map((n) => ({
        ...n,
        state: n.id === nodeId ? "active" : visited.has(n.id) ? "visited" : "default",
      })),
      edges,
      output: out.join(" → "),
    };
  });
  return {
    id: "tree_traversal",
    title: "Tree Traversal (Preorder DFS)",
    category: "Non-Linear",
    summary: "Explores each subtree recursively: root first, then left branch, then right branch.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(h)",
    code: [
      "def preorder(node):",
      "    if not node: return; visit(node.val)",
      "    preorder(node.left); preorder(node.right)",
    ],
    frames,
  };
}

function makeGraphTraversal(mode: "graph_bfs" | "graph_dfs"): VizScenario {
  const baseNodes: VizGraphNode[] = [
    { id: "A", label: "A", x: 64, y: 100, state: "default" },
    { id: "B", label: "B", x: 146, y: 42, state: "default" },
    { id: "C", label: "C", x: 146, y: 158, state: "default" },
    { id: "D", label: "D", x: 244, y: 42, state: "default" },
    { id: "E", label: "E", x: 244, y: 158, state: "default" },
    { id: "F", label: "F", x: 312, y: 100, state: "default" },
  ];
  const edges: VizGraphEdge[] = [
    { from: "A", to: "B" },
    { from: "A", to: "C" },
    { from: "B", to: "D" },
    { from: "C", to: "E" },
    { from: "D", to: "F" },
    { from: "E", to: "F" },
  ];
  const adj: Record<string, string[]> = {
    A: ["B", "C"],
    B: ["A", "D"],
    C: ["A", "E"],
    D: ["B", "F"],
    E: ["C", "F"],
    F: ["D", "E"],
  };

  const frontier: string[] = ["A"];
  const visited = new Set<string>();
  const out: string[] = [];
  const frames: VizFrame[] = [];
  let step = 0;

  while (frontier.length > 0 && step < 20) {
    const curr = mode === "graph_bfs" ? frontier.shift()! : frontier.pop()!;
    if (visited.has(curr)) continue;
    visited.add(curr);
    out.push(curr);
    for (const nbr of adj[curr]) {
      if (!visited.has(nbr) && !frontier.includes(nbr)) {
        frontier.push(nbr);
      }
    }
    frames.push({
      step: step++,
      line: 3,
      caption:
        mode === "graph_bfs"
          ? `Dequeue ${curr}, add unvisited neighbors to BFS queue.`
          : `Pop ${curr}, push unvisited neighbors onto DFS stack.`,
      actionTag: mode === "graph_bfs" ? "BFS" : "DFS",
      variables: [
        { name: "current", value: curr, address: "0x800", type: "Node", changed: true },
        { name: "frontier", value: `[${frontier.join(", ")}]`, address: "0x804", type: "list", changed: true },
      ],
      queue: mode === "graph_bfs" ? [...frontier] : undefined,
      stack: mode === "graph_dfs" ? [...frontier] : undefined,
      nodes: baseNodes.map((n) => ({
        ...n,
        state: n.id === curr ? "active" : visited.has(n.id) ? "visited" : frontier.includes(n.id) ? "frontier" : "default",
      })),
      edges: edges.map((e) => ({ ...e, active: e.from === curr || e.to === curr })),
      output: out.join(" → "),
    });
  }

  return {
    id: mode,
    title: mode === "graph_bfs" ? "Graph Breadth-First Search (BFS)" : "Graph Depth-First Search (DFS)",
    category: "Non-Linear",
    summary:
      mode === "graph_bfs"
        ? "Expands vertices level by level using a FIFO queue."
        : "Explores deep along each branch before backtracking using a LIFO stack.",
    timeComplexity: "O(V + E)",
    spaceComplexity: "O(V)",
    code:
      mode === "graph_bfs"
        ? ["q = deque([start]); visited = set()", "while q: u = q.popleft()", "    for v in graph[u]: enqueue(v)"]
        : ["stack = [start]; visited = set()", "while stack: u = stack.pop()", "    for v in graph[u]: stack.append(v)"],
    frames,
  };
}

function makeDpFibonacci(n: number): VizScenario {
  const size = Math.max(4, Math.min(9, n));
  const table: Array<number | null> = Array.from({ length: size + 1 }, () => null);
  const frames: VizFrame[] = [];
  let step = 0;

  table[0] = 0;
  table[1] = 1;
  frames.push({
    step: step++,
    line: 2,
    caption: "Seed base cases dp[0] = 0 and dp[1] = 1.",
    actionTag: "SEED",
    variables: [{ name: "n", value: String(size), address: "0x900", type: "int" }],
    dpTable: table.map((value, index) => ({ index, value, updated: index <= 1 })),
  });

  for (let i = 2; i <= size; i++) {
    table[i] = (table[i - 1] ?? 0) + (table[i - 2] ?? 0);
    frames.push({
      step: step++,
      line: 3,
      caption: `dp[${i}] = dp[${i - 1}](${table[i - 1]}) + dp[${i - 2}](${table[i - 2]}) = ${table[i]}.`,
      actionTag: "FILL",
      variables: [
        { name: "i", value: String(i), address: "0x904", type: "int", changed: true },
        { name: `dp[${i}]`, value: String(table[i]), address: `0x92${i}`, type: "int", changed: true },
      ],
      dpTable: table.map((value, index) => ({
        index,
        value,
        active: index === i - 1 || index === i - 2,
        updated: index === i,
      })),
      output: String(table[i]),
    });
  }

  return {
    id: "dp_fibonacci",
    title: "Dynamic Programming (Fibonacci Table)",
    category: "DP",
    summary: "Stores subproblem answers bottom-up so each state is computed exactly once.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(n)",
    code: [
      "dp = [0] * (n + 1)",
      "dp[0], dp[1] = 0, 1",
      "for i in range(2, n + 1): dp[i] = dp[i-1] + dp[i-2]",
    ],
    frames,
  };
}

function makeLoops(inputArr: number[]): VizScenario {
  const arr = inputArr.slice(0, 6);
  let total = 0;
  const frames: VizFrame[] = arr.map((val, idx) => {
    total += val;
    return {
      step: idx,
      line: 3,
      caption: `Iteration ${idx + 1}: add ${val} → running total = ${total}.`,
      actionTag: `ITER #${idx + 1}`,
      variables: [
        { name: "i", value: String(idx), address: "0x010", type: "int", changed: true },
        { name: "val", value: String(val), address: "0x014", type: "int", changed: true },
        { name: "total", value: String(total), address: "0x018", type: "int", changed: true },
      ],
      array: [...arr],
      pointers: [{ index: idx, label: "i", color: "#6366f1" }],
      output: String(total),
    };
  });
  return {
    id: "loops",
    title: "Loop Iterations",
    category: "Foundations",
    summary: "Step through every loop cycle and watch accumulator state update in memory.",
    timeComplexity: "O(n)",
    spaceComplexity: "O(1)",
    code: ["total = 0", "for i, val in enumerate(nums):", "    total += val", "print(total)"],
    frames,
  };
}

function makeMemoryDemo(): VizScenario {
  return {
    id: "memory",
    title: "Variables, Memory & References",
    category: "Foundations",
    summary: "Illustrates how values are allocated on the stack/heap and shared via references.",
    timeComplexity: "O(1)",
    spaceComplexity: "O(1)",
    code: [
      "a = 10",
      "b = [1, 2, 3]",
      "alias = b",
      "alias.append(4)",
    ],
    frames: [
      {
        step: 0,
        line: 1,
        caption: "Allocate integer 10 and bind name `a` to address 0x0A0.",
        actionTag: "ALLOC",
        variables: [{ name: "a", value: "10", address: "0x0A0", type: "int", changed: true }],
      },
      {
        step: 1,
        line: 2,
        caption: "Allocate list object [1, 2, 3] on the heap at 0xB10 and bind `b`.",
        actionTag: "HEAP",
        variables: [
          { name: "a", value: "10", address: "0x0A0", type: "int" },
          { name: "b", value: "[1, 2, 3]", address: "0xB10", type: "list", changed: true },
        ],
        array: [1, 2, 3],
      },
      {
        step: 2,
        line: 3,
        caption: "`alias = b` copies the reference — both names point to 0xB10!",
        actionTag: "REF",
        variables: [
          { name: "a", value: "10", address: "0x0A0", type: "int" },
          { name: "b", value: "[1, 2, 3]", address: "0xB10", type: "list" },
          { name: "alias", value: "→ 0xB10", address: "0xB10", type: "ref", changed: true, refTarget: "b" },
        ],
        array: [1, 2, 3],
      },
      {
        step: 3,
        line: 4,
        caption: "Mutating `alias.append(4)` updates `b` as well because they share address 0xB10.",
        actionTag: "MUTATE",
        variables: [
          { name: "a", value: "10", address: "0x0A0", type: "int" },
          { name: "b", value: "[1, 2, 3, 4]", address: "0xB10", type: "list", changed: true },
          { name: "alias", value: "[1, 2, 3, 4]", address: "0xB10", type: "ref", changed: true, refTarget: "b" },
        ],
        array: [1, 2, 3, 4],
        foundIndex: 3,
        output: "[1, 2, 3, 4]",
      },
    ],
  };
}

export interface GeneratorOptions {
  array?: number[];
  target?: number;
  n?: number;
  items?: string[];
}

export function buildVizScenario(concept: VizConceptId, opts: GeneratorOptions = {}): VizScenario {
  const arr = opts.array && opts.array.length > 0 ? opts.array : [7, 3, 9, 1, 5, 4];
  const target = opts.target ?? (arr.includes(5) ? 5 : arr[Math.floor(arr.length / 2)]);
  const n = opts.n ?? 5;
  const items = opts.items && opts.items.length > 0 ? opts.items : ["A", "B", "C", "D"];

  switch (concept) {
    case "bubble_sort":
      return makeBubbleSort(arr);
    case "insertion_sort":
      return makeInsertionSort(arr);
    case "binary_search":
      return makeBinarySearch(arr, target);
    case "linear_search":
      return makeLinearSearch(arr, target);
    case "array_pointers":
      return makeTwoPointers(arr, opts.target ?? 10);
    case "recursion":
      return makeRecursion(n);
    case "stack":
      return makeStackQueue("stack", items);
    case "queue":
      return makeStackQueue("queue", items);
    case "tree_traversal":
      return makeTreeTraversal();
    case "graph_bfs":
      return makeGraphTraversal("graph_bfs");
    case "graph_dfs":
      return makeGraphTraversal("graph_dfs");
    case "dp_fibonacci":
      return makeDpFibonacci(n);
    case "loops":
      return makeLoops(arr);
    case "memory":
    default:
      return makeMemoryDemo();
  }
}
