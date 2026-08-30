"use client";

import Link from "next/link";
import { Wallet } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact } from "@/lib/utils";

export default function MonetizationPage() {
  const { data, loading, error } = useApiData(() => api.listNiches({ sort_by: "monetization", limit: 50 }), []);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Wallet size={20} className="text-accent" />
        <div>
          <h1 className="text-2xl font-bold text-base-text">Monetization Intelligence</h1>
          <p className="mt-1 text-sm text-base-muted">
            Niches ranked by overall monetization fit — viral reach and monetizability are scored independently, so
            a very viral niche with weak monetization won&apos;t automatically rank first here.
          </p>
        </div>
      </div>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && <EmptyBlock message="Scan a niche to see its monetization breakdown." />}

      {data && data.items.length > 0 && (
        <Table>
          <Thead>
            <Tr>
              <Th>Niche</Th>
              <Th>Category</Th>
              <Th>Monetization score</Th>
              <Th>Opportunity score</Th>
              <Th>Videos analyzed</Th>
              <Th></Th>
            </Tr>
          </Thead>
          <tbody>
            {data.items.map((n) => (
              <Tr key={n.id}>
                <Td className="font-medium">{n.name}</Td>
                <Td className="text-xs text-base-muted">{n.category || "—"}</Td>
                <Td className="font-semibold text-accent">{n.monetization_score.toFixed(0)}</Td>
                <Td>{n.opportunity_score.toFixed(0)}</Td>
                <Td>{formatExact(n.videos_analyzed)}</Td>
                <Td>
                  <Link href={`/niches/${n.id}`} className="text-xs text-accent hover:underline">
                    View breakdown →
                  </Link>
                </Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  );
}
