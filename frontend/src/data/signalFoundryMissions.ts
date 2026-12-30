import type { VizConceptId } from "../components/viz/types";

export interface FoundryMission {
  id: number;
  code: string;
  title: string;
  sector: string;
  story: string;
  aiGuide: string;
  goal: string;
  sampleInput: string;
  expectedOutput: string;
  patternOptions: string[];
  correctPattern: string;
  vizConcept: VizConceptId;
  challengePrompt: string;
  correctSteps: string[];
  starterCode: string;
  xpReward: number;
  coinReward: number;
  badge: string;
}

/**
 * 100% original orbital relay missions for Signal Foundry.
 * Guided progression: Intro -> AI Guide -> Understand -> Pattern -> Logic Challenge ->
 * Visualization -> Code Editor Unlock -> Run Code -> Celebration -> Rewards -> Next Unlock.
 */
export const FOUNDRY_MISSIONS: ReadonlyArray<FoundryMission> = [
  {
    id: 1,
    code: "SF-01",
    title: "Relay Boot",
    sector: "Alpha Dock",
    story:
      "Orbital Station 7 went silent after a solar flare. Guide Nova, our relay courier drone, to catch incoming telemetry packet 42 and beam it into the uplink transmitter.",
    aiGuide:
      "Before sending any commands, ask yourself: where does the packet live first, and what single instruction forwards it to the output bay?",
    goal: "Store the value 42 in memory slot `packet`, then transmit (print) it.",
    sampleInput: "42",
    expectedOutput: "42",
    patternOptions: ["Variables & Output", "Binary Search", "Graph BFS", "Dynamic Programming"],
    correctPattern: "Variables & Output",
    vizConcept: "memory",
    challengePrompt: "Drag the conveyor instructions into the exact boot order.",
    correctSteps: [
      "Read incoming telemetry packet",
      "Store value inside memory slot",
      "Transmit slot value to output bay",
    ],
    starterCode: "# Relay Boot — emit the packet value\npacket = 42\n# Print the packet below:\n",
    xpReward: 120,
    coinReward: 40,
    badge: "Signal Spark",
  },
  {
    id: 2,
    code: "SF-02",
    title: "Pulse Accumulator",
    sector: "Capacitor Bay",
    story:
      "Backup batteries need the exact sum of energy pulses arriving on the belt: [3, 5, 7, 9]. Nova must fold every pulse into one accumulator slot before discharging.",
    aiGuide:
      "Instead of writing separate variables for each pulse, what loop invariant keeps your accumulator accurate after every single step?",
    goal: "Compute and print the total sum of [3, 5, 7, 9].",
    sampleInput: "3, 5, 7, 9",
    expectedOutput: "24",
    patternOptions: ["Loop Accumulator", "Recursion", "Stack LIFO", "Tree Traversal"],
    correctPattern: "Loop Accumulator",
    vizConcept: "loops",
    challengePrompt: "Order the accumulator cycle so no pulse is missed or overwritten.",
    correctSteps: [
      "Initialize total accumulator to 0",
      "Loop over each pulse on the conveyor",
      "Add current pulse into total",
      "Discharge final total to output",
    ],
    starterCode: "# Pulse Accumulator\npulses = [3, 5, 7, 9]\ntotal = 0\n# Accumulate and print total\n",
    xpReward: 160,
    coinReward: 60,
    badge: "Charge Carrier",
  },
  {
    id: 3,
    code: "SF-03",
    title: "Mirror Buffer",
    sector: "Echo Corridor",
    story:
      "A mirrored satellite reversed its packet order! Help Nova pair up the front and back slots of [1, 2, 3, 4] and output the target pair summing to 5 (first match: 1 4).",
    aiGuide:
      "When a sorted belt has a low end and a high end, how can two pointers narrow the search without checking every pair?",
    goal: "Print the pair from sorted [1, 2, 3, 4] whose sum equals 5 as `1 4`.",
    sampleInput: "1, 2, 3, 4 (target 5)",
    expectedOutput: "1 4",
    patternOptions: ["Two Pointers", "Queue FIFO", "Bubble Sort", "Variables & Output"],
    correctPattern: "Two Pointers",
    vizConcept: "array_pointers",
    challengePrompt: "Sequence the two-pointer scan logic.",
    correctSteps: [
      "Place left pointer at start and right at end",
      "Compute sum of both pointer slots",
      "Shift pointer inward based on comparison",
      "Emit the matching pair when sum hits target",
    ],
    starterCode:
      "# Mirror Buffer — Two Pointers\narr = [1, 2, 3, 4]\ntarget = 5\nl, r = 0, len(arr) - 1\n# Move pointers and print f'{arr[l]} {arr[r]}'\n",
    xpReward: 200,
    coinReward: 80,
    badge: "Pointer Pilot",
  },
  {
    id: 4,
    code: "SF-04",
    title: "Harmonic Stack",
    sector: "Resonance Core",
    story:
      "The dish amplifier doubles its signal in recursive waves. Compute factorial(5) so Nova can lock the harmonic frequency.",
    aiGuide:
      "Every recursive wave needs a clear stopping floor. What happens if you forget the base case when n reaches 1?",
    goal: "Write a recursive function `factorial(n)` and print `factorial(5)`.",
    sampleInput: "n = 5",
    expectedOutput: "120",
    patternOptions: ["Recursion", "Linear Search", "Graph DFS", "Queue FIFO"],
    correctPattern: "Recursion",
    vizConcept: "recursion",
    challengePrompt: "Arrange the recursive call-stack lifecycle.",
    correctSteps: [
      "Check base case n <= 1 and return 1",
      "Push recursive call for n - 1 onto stack",
      "Multiply n by returned sub-result",
      "Unwind frame and emit final harmonic",
    ],
    starterCode:
      "# Harmonic Stack — Recursion\ndef factorial(n):\n    if n <= 1:\n        return 1\n    # Return recursive product\n\nprint(factorial(5))\n",
    xpReward: 250,
    coinReward: 100,
    badge: "Stack Architect",
  },
  {
    id: 5,
    code: "SF-05",
    title: "Spectrum Lock",
    sector: "Beacon Array",
    story:
      "Deep-space telemetry is ordered across sorted frequencies [2, 5, 8, 12, 16, 23]. Locate index of frequency 16 in logarithmic steps!",
    aiGuide:
      "Check the middle channel first. Since the spectrum is sorted, which half can Nova safely power down right away?",
    goal: "Use binary search to find and print the index of `16` inside `[2, 5, 8, 12, 16, 23]`.",
    sampleInput: "target = 16",
    expectedOutput: "4",
    patternOptions: ["Binary Search", "Bubble Sort", "Stack LIFO", "Loop Accumulator"],
    correctPattern: "Binary Search",
    vizConcept: "binary_search",
    challengePrompt: "Arrange the binary search halving loop.",
    correctSteps: [
      "Set low = 0 and high = len(arr) - 1",
      "Compute mid index of active window",
      "Compare arr[mid] against target frequency",
      "Discard irrelevant half or return mid index",
    ],
    starterCode:
      "# Spectrum Lock — Binary Search\narr = [2, 5, 8, 12, 16, 23]\ntarget = 16\nlow, high = 0, len(arr) - 1\n# Find and print the index of target\n",
    xpReward: 320,
    coinReward: 140,
    badge: "Logarithm Ace",
  },
  {
    id: 6,
    code: "SF-06",
    title: "Nexus Online",
    sector: "Command Spire",
    story:
      "Final sector! Rebuild the power-scaling table using bottom-up Dynamic Programming to compute the 7th Fibonacci relay power level (dp[7] = 13).",
    aiGuide:
      "Instead of recomputing earlier relay levels over and over, how does saving each answer in a small table keep the spire lightning fast?",
    goal: "Fill a DP table bottom-up and print `dp[7]` (expected: `13`).",
    sampleInput: "n = 7",
    expectedOutput: "13",
    patternOptions: ["Dynamic Programming", "Linear Search", "Variables & Output", "Graph BFS"],
    correctPattern: "Dynamic Programming",
    vizConcept: "dp_fibonacci",
    challengePrompt: "Sequence the bottom-up DP build.",
    correctSteps: [
      "Allocate dp table sized n + 1",
      "Seed base states dp[0] = 0 and dp[1] = 1",
      "Fill dp[i] = dp[i-1] + dp[i-2] in order",
      "Transmit final dp[n] to bring Nexus online",
    ],
    starterCode:
      "# Nexus Online — Bottom-Up DP\nn = 7\ndp = [0] * (n + 1)\ndp[0], dp[1] = 0, 1\n# Fill dp table and print dp[n]\n",
    xpReward: 450,
    coinReward: 200,
    badge: "Foundry Commander",
  },
];
