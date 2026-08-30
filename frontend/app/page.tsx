"use client";

import Link from "next/link";
import { Flame, Gem, LineChart, Sparkles, TrendingUp, Wallet } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { NicheCard } from "@/components/niche-card";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { Button } from "@/components/ui/button";
import type { NicheSummary } from "@/lib/types";

const SECTIONS: { key: keyof Awaited<ReturnType<typeof api.dashboard>>; title: string; icon: React.ElementType }[] = [
  { key: "top_emerging_niches", title: "Top Emerging Niches", icon: TrendingUp },
  { key: "best_small_creator_niches", title: "Best Small Creator Niches", icon: Sparkles },
  { key: "best_monetizable_niches", title: "Best Monetizable Niches", icon: Wallet },
  { key: "fastest_growing_niches", title: "Fastest Growing Niches", icon: LineChart },
  { key: "most_viral_niches", title: "Most Viral Niches", icon: Flame },
  { key: "hidden_opportunities", title: "Hidden Opportunities", icon: Gem },
];

export default function DashboardPage() {
  const { data, loading, error } = useApiData(() => api.dashboard(4), []);

  const totalNiches = data
    ? new Set(Object.values(data).flat().map((n) => n.id)).size
    : 0;

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-base-text">
            TikTok <span className="text-gradient-accent">Market Intelligence</span>
          </h1>
          <p className="mt-1 text-sm text-base-muted">
            Real, reproducible statistics — never a guess dressed up as a conclusion.
          </p>
        </div>
        <Link href="/niches">
          <Button>
            <Sparkles size={16} /> Scan a niche
          </Button>
        </Link>
      </div>

      {loading && <LoadingBlock label="Loading dashboard…" />}
      {error && <ErrorBlock message={error} />}

      {data && totalNiches === 0 && (
        <EmptyBlock message="No niches scanned yet. Head to Niche Finder and run your first scan to populate the dashboard." />
      )}

      {data &&
        totalNiches > 0 &&
        SECTIONS.map(({ key, title, icon: Icon }) => {
          const items = data[key] as NicheSummary[];
          if (!items || items.length === 0) return null;
          return (
            <section key={key}>
              <div className="mb-3 flex items-center gap-2">
                <Icon size={16} className="text-accent" />
                <h2 className="text-sm font-semibold uppercase tracking-wide text-base-text">{title}</h2>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {items.map((n) => (
                  <NicheCard key={n.id} niche={n} />
                ))}
              </div>
            </section>
          );
        })}

      {data && totalNiches > 0 && SECTIONS.every(({ key }) => !(data[key] as NicheSummary[])?.length) && (
        <EmptyBlock message="Not enough data yet to populate these sections. Keep scanning niches." />
      )}
    </div>
  );
}
