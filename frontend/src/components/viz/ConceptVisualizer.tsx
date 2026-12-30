import { useMemo } from "react";
import { buildVizScenario, detectVizConcept } from "./algorithmGenerators";
import { UniversalVisualizer } from "./UniversalVisualizer";
import type { VizConceptId } from "./types";

interface ConceptVisualizerProps {
  hintText: string;
  concept?: VizConceptId;
  compact?: boolean;
  label?: string;
}

/**
 * Drop-in visual explanation widget that automatically picks and animates the
 * best matching algorithm/data-structure visualization for any lesson, AI reply,
 * problem statement, interview turn, or debug session.
 */
export function ConceptVisualizer({
  hintText,
  concept,
  compact = true,
  label = "Visual Explanation",
}: ConceptVisualizerProps) {
  const resolvedId = concept ?? detectVizConcept(hintText);
  const scenario = useMemo(() => buildVizScenario(resolvedId), [resolvedId]);

  return (
    <div className="space-y-2">
      <p className="text-[10px] font-bold tracking-wider text-indigo-400 uppercase">{label}</p>
      <UniversalVisualizer scenario={scenario} compact={compact} defaultHeight={compact ? 290 : 420} />
    </div>
  );
}
