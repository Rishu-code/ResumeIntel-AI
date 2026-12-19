import { Badge } from "@/components/ui/feedback-primitives";
import { CONFIDENCE_LABELS, confidenceLevel } from "@/features/resumes/labels";

const TONES = {
  high: "success",
  medium: "warning",
  low: "error",
  none: "neutral",
} as const;

/** Shows how sure the parser is about one field. The text is always visible, not colour alone. */
export function ConfidenceBadge({ confidence }: { confidence: number }) {
  const level = confidenceLevel(confidence);
  const percent = Math.round(confidence * 100);
  const label =
    level === "none" ? CONFIDENCE_LABELS.none : `${CONFIDENCE_LABELS[level]} (${percent}%)`;
  return (
    <Badge tone={TONES[level]} className="shrink-0">
      {label}
    </Badge>
  );
}
