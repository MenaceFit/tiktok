"use client";

import Link from "next/link";
import { Bookmark, X } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatPercent } from "@/lib/utils";

export default function WatchlistPage() {
  const { data, loading, error, refetch } = useApiData(() => api.watchlist(), []);

  async function handleRemove(nicheId: number) {
    await api.unwatchNiche(nicheId);
    refetch();
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Bookmark size={20} className="text-accent" />
        <div>
          <h1 className="text-2xl font-bold text-base-text">Watchlist</h1>
          <p className="mt-1 text-sm text-base-muted">Niches you&apos;re following. Open one to take a fresh trend snapshot.</p>
        </div>
      </div>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && (
        <EmptyBlock message="Nothing on your watchlist yet — click Watch on any niche report to add it here." />
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.items.map((w) => (
          <Card key={w.watch_id} className="p-4">
            <div className="flex items-start justify-between">
              <Link href={`/niches/${w.niche_id}`} className="font-semibold text-base-text hover:text-accent">
                {w.niche_name}
              </Link>
              <button onClick={() => handleRemove(w.niche_id)} className="text-base-muted hover:text-signal-red">
                <X size={16} />
              </button>
            </div>
            <div className="mt-2 flex items-center gap-4 text-xs text-base-muted">
              <span>Score: {w.opportunity_score?.toFixed(0) ?? "—"}</span>
              <span>Growth: {w.growth_rate === null ? "insufficient data" : formatPercent(w.growth_rate)}</span>
            </div>
            <div className="mt-2 text-[11px] text-base-muted">
              Added {new Date(w.added_at).toLocaleDateString()}
            </div>
            <Button
              variant="outline"
              size="sm"
              className="mt-3 w-full"
              onClick={() => api.trendSnapshot(w.niche_id)}
            >
              Take trend snapshot
            </Button>
          </Card>
        ))}
      </div>
    </div>
  );
}
