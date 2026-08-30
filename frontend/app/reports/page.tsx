"use client";

import Link from "next/link";
import { FileDown } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/confidence-badge";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact } from "@/lib/utils";

const FORMATS = ["csv", "json", "excel", "pdf"];

export default function ReportsPage() {
  const { data, loading, error } = useApiData(() => api.listNiches({ limit: 100 }), []);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <FileDown size={20} className="text-accent" />
        <div>
          <h1 className="text-2xl font-bold text-base-text">Reports</h1>
          <p className="mt-1 text-sm text-base-muted">Export any scanned niche as CSV, JSON, Excel, or PDF.</p>
        </div>
      </div>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && <EmptyBlock message="No niche reports yet — scan one first." />}

      {data && data.items.length > 0 && (
        <Table>
          <Thead>
            <Tr>
              <Th>Niche</Th>
              <Th>Score</Th>
              <Th>Confidence</Th>
              <Th>Dataset</Th>
              <Th>Export</Th>
            </Tr>
          </Thead>
          <tbody>
            {data.items.map((n) => (
              <Tr key={n.id}>
                <Td>
                  <Link href={`/niches/${n.id}`} className="font-medium text-base-text hover:text-accent">
                    {n.name}
                  </Link>
                </Td>
                <Td className="font-semibold text-accent">{n.opportunity_score.toFixed(0)}</Td>
                <Td><ConfidenceBadge label={n.confidence_label} /></Td>
                <Td className="text-xs text-base-muted">
                  {formatExact(n.creators_analyzed)} creators · {formatExact(n.videos_analyzed)} videos
                </Td>
                <Td>
                  <div className="flex gap-1">
                    {FORMATS.map((fmt) => (
                      <a key={fmt} href={api.exportUrl(n.id, fmt)}>
                        <Button variant="outline" size="sm">{fmt.toUpperCase()}</Button>
                      </a>
                    ))}
                  </div>
                </Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  );
}
