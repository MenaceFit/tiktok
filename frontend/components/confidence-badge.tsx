import { Badge } from "@/components/ui/badge";
import { titleCase } from "@/lib/utils";

const LABEL_TONE: Record<string, "green" | "amber" | "red" | "neutral"> = {
  strong: "green",
  reliable: "green",
  preliminary: "amber",
  insufficient_data: "red",
};

export function ConfidenceBadge({ label, score }: { label: string; score?: number }) {
  const tone = LABEL_TONE[label] ?? "neutral";
  return (
    <Badge tone={tone} title="Based on sample size, data freshness and completeness">
      Confidence: {titleCase(label)}
      {typeof score === "number" ? ` (${Math.round(score)}%)` : ""}
    </Badge>
  );
}
