"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Search, Sparkles, Telescope } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { NicheCard } from "@/components/niche-card";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";

const SORT_OPTIONS = [
  { value: "opportunity_score", label: "Opportunity score" },
  { value: "growth", label: "Growth rate" },
  { value: "viral", label: "Million-view rate" },
  { value: "monetization", label: "Monetization score" },
  { value: "small_creator_success", label: "Small creator success" },
  { value: "competition", label: "Competition advantage" },
];

export default function NicheFinderPage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [includeSubNiches, setIncludeSubNiches] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("opportunity_score");

  const { data, loading, error, refetch } = useApiData(() => api.listNiches({ sort_by: sortBy, limit: 48 }), [sortBy]);

  async function handleScan(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setScanning(true);
    setScanError(null);
    try {
      const result = await api.scanNiche(query.trim(), includeSubNiches);
      router.push(`/niches/${result.niche.niche.id}`);
    } catch (err) {
      setScanError(err instanceof ApiError ? err.message : "Scan failed — check the backend is running.");
    } finally {
      setScanning(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-base-text">Niche Finder</h1>
        <p className="mt-1 text-sm text-base-muted">
          Search by keyword, hashtag, or niche name. Every score below is computed from data collected for that
          exact query — nothing is pre-baked.
        </p>
      </div>

      <Card className="p-5">
        <form onSubmit={handleScan} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-base-muted" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="looksmaxing, #skincare, money, fitness…"
              className="pl-9"
            />
          </div>
          <label className="flex items-center gap-2 whitespace-nowrap text-sm text-base-muted">
            <input
              type="checkbox"
              checked={includeSubNiches}
              onChange={(e) => setIncludeSubNiches(e.target.checked)}
              className="h-4 w-4 rounded border-base-border bg-base-bg accent-accent"
            />
            Include known sub-niches
          </label>
          <Button type="submit" disabled={scanning}>
            <Sparkles size={16} />
            {scanning ? "Scanning…" : "Scan"}
          </Button>
        </form>
        {scanning && (
          <p className="mt-3 text-xs text-base-muted">
            Ingesting creators and videos and computing every statistic from scratch — a full scan with sub-niches
            can take up to a minute.
          </p>
        )}
        {scanError && <div className="mt-3"><ErrorBlock message={scanError} /></div>}
      </Card>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-base-text">
          <Telescope size={16} className="text-accent" /> All scanned niches
        </div>
        <div className="flex items-center gap-2">
          <Select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            {SORT_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                Sort by {o.label}
              </option>
            ))}
          </Select>
          <Button variant="outline" size="sm" onClick={refetch} type="button">
            Refresh
          </Button>
        </div>
      </div>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && (
        <EmptyBlock message="Nothing scanned yet — run a scan above to see it appear here." />
      )}
      {data && data.items.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.items.map((n) => (
            <NicheCard key={n.id} niche={n} />
          ))}
        </div>
      )}
    </div>
  );
}
