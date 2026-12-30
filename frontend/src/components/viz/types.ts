export type VizConceptId =
  | "array_pointers"
  | "bubble_sort"
  | "insertion_sort"
  | "linear_search"
  | "binary_search"
  | "loops"
  | "recursion"
  | "stack"
  | "queue"
  | "tree_traversal"
  | "graph_bfs"
  | "graph_dfs"
  | "dp_fibonacci"
  | "memory";

export interface VizMemorySlot {
  name: string;
  value: string;
  address: string;
  type: string;
  changed?: boolean;
  refTarget?: string;
}

export interface VizGraphNode {
  id: string;
  label: string;
  x: number;
  y: number;
  state: "default" | "active" | "visited" | "frontier" | "found";
}

export interface VizGraphEdge {
  from: string;
  to: string;
  active?: boolean;
}

export interface VizFrame {
  step: number;
  line: number;
  caption: string;
  actionTag: string;
  variables: VizMemorySlot[];
  array?: number[];
  pointers?: Array<{ index: number; label: string; color: string }>;
  comparing?: number[];
  swapping?: number[];
  sorted?: number[];
  foundIndex?: number | null;
  stack?: string[];
  queue?: string[];
  callStack?: string[];
  nodes?: VizGraphNode[];
  edges?: VizGraphEdge[];
  dpTable?: Array<{ index: number; value: number | null; active?: boolean; updated?: boolean }>;
  output?: string;
  condition?: { expr: string; result: boolean };
}

export interface VizScenario {
  id: VizConceptId;
  title: string;
  category: "Foundations" | "Linear" | "Algorithms" | "Non-Linear" | "DP";
  summary: string;
  timeComplexity: string;
  spaceComplexity: string;
  code: string[];
  frames: VizFrame[];
}

export interface VizConceptMeta {
  id: VizConceptId;
  label: string;
  category: VizScenario["category"];
  timeComplexity: string;
  spaceComplexity: string;
  summary: string;
}
