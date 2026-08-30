"use client";

import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card } from "@/components/ui/card";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact, formatPercent } from "@/lib/utils";

const ROWS: { label: string; key: string; format: (v: number | null) => string }[] = [
  { label: "Opportunity score", key: "opportunity_score", format: (v) => (v ?? 0).toFixed(0) },
  { label: "Growth rate", key: "growth_rate", format: (v) => (v === null ? "Insufficient data" : formatPercent(v)) },
  { label: "Million-view rate", key: "million_view_rate", format: (v) => formatPercent(v) },
  { label: "Small creator success", key: "small_creator_success_score", format: (v) => (v ?? 0).toFixed(0) },
  { label: "Monetization score", key: "monetization_score", format: (v) => (v ?? 0).toFixed(0) },
  { label: "Competition advantage", key: "competition_advantage_score", format: (v) => (v ?? 0).toFixed(0) },
  { label: "Creators analyzed", key: "creators_analyzed", format: (v) => formatExact(v) },
  { label: "Videos analyzed", key: "videos_analyzed", format: (v) => formatExact(v) },
];

export default function ComparePage() {
  const { data: niches } = useApiData(() => api.listNiches({ limit: 100 }), []);
  const [selected, setSelected] = useState<number[]>([]);

  const { data: comparison, loading, error } = useApiData(
    () => (selected.length >= 2 ? api.compareNiches(selected) : Promise.resolve(null)),
    [selected.join(",")]
  );

  function toggle(id: number) {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 4) return prev;
      return [...prev, id];
    });
  }

  const best = useMemo(() => {
    if (!comparison) return {};
    const map: Record<string, number> = {};
    for (const row of ROWS) {
      let bestId = -1;
      let bestVal = -Infinity;
      for (const item of comparison.items) {
        const raw = (item as unknown as Record<string, number | null>)[row.key];
        if (raw !== null && raw !== undefined && raw > bestVal) {
          bestVal = raw;
          bestId = item.id;
        }
      }
      map[row.key] = bestId;
    }
    return map;
  }, [comparison]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-base-text">Compare Niches</h1>
        <p className="mt-1 text-sm text-base-muted">Pick 2-4 niches to compare side by side.</p>
      </div>

      <Card className="flex flex-wrap gap-2 p-4">
        {niches?.items.map((n) => (
          <button
            key={n.id}
            onClick={() => toggle(n.id)}
            className={`rounded-full border px-3 py-1.5 text-xs transition-colors ${
              selected.includes(n.id)
                ? "border-accent/50 bg-accent/15 text-accent"
                : "border-base-border text-base-muted hover:text-base-text"
            }`}
          >
            {n.name}
          </button>
        ))}
        {!niches?.items.length && <span className="text-xs text-base-muted">No niches scanned yet.</span>}
      </Card>

      {selected.length < 2 && <EmptyBlock message="Select at least two niches to compare." />}
      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}

      {comparison && comparison.items.length >= 2 && (
        <Table>
          <Thead>
            <Tr>
              <Th>Metric</Th>
              {comparison.items.map((n) => (
                <Th key={n.id}>{n.name}</Th>
              ))}
            </Tr>
          </Thead>
          <tbody>
            {ROWS.map((row) => (
              <Tr key={row.key}>
                <Td className="text-base-muted">{row.label}</Td>
                {comparison.items.map((n) => {
                  const raw = (n as unknown as Record<string, number | null>)[row.key];
                  const isBest = best[row.key] === n.id;
                  return (
                    <Td key={n.id} className={isBest ? "font-semibold text-accent" : ""}>
                      {row.format(raw)}
                    </Td>
                  );
                })}
              </Tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  );
}
