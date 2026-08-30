"use client";

import { useState } from "react";
import Link from "next/link";
import { Gem, Search } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact, formatMultiple, formatPercent } from "@/lib/utils";

const FOLLOWER_BUCKETS = [
  { label: "Any followers", min: "", max: "" },
  { label: "10K - 20K", min: "10000", max: "20000" },
  { label: "20K - 50K", min: "20000", max: "50000" },
  { label: "50K - 100K", min: "50000", max: "100000" },
  { label: "100K - 250K", min: "100000", max: "250000" },
];

const SORT_OPTIONS = [
  { value: "small_creator_score", label: "Small creator score" },
  { value: "viral_rate", label: "Viral video rate" },
  { value: "median_views", label: "Median views" },
  { value: "p90", label: "P90 views" },
  { value: "million_view_rate", label: "Million-view rate" },
  { value: "views_per_follower", label: "Views per follower" },
];

export default function CreatorsPage() {
  const [bucket, setBucket] = useState(0);
  const [sortBy, setSortBy] = useState("small_creator_score");
  const [lookup, setLookup] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupError, setLookupError] = useState<string | null>(null);

  const b = FOLLOWER_BUCKETS[bucket];
  const { data, loading, error, refetch } = useApiData(
    () => api.listCreators({ min_followers: b.min || undefined, max_followers: b.max || undefined, sort_by: sortBy, limit: 30 }),
    [bucket, sortBy]
  );

  async function handleLookup(e: React.FormEvent) {
    e.preventDefault();
    if (!lookup.trim()) return;
    setLookupLoading(true);
    setLookupError(null);
    try {
      await api.lookupCreator(lookup.trim().replace(/^@/, ""));
      refetch();
    } catch (err) {
      setLookupError(err instanceof ApiError ? err.message : "Lookup failed.");
    } finally {
      setLookupLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-base-text">Creator Explorer</h1>
        <p className="mt-1 text-sm text-base-muted">
          The 10k-50k band is the one this whole product is built around — accounts converting a modest audience
          into disproportionate reach.
        </p>
      </div>

      <Card className="p-4">
        <form onSubmit={handleLookup} className="flex gap-2">
          <div className="relative flex-1 max-w-sm">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-base-muted" />
            <Input
              value={lookup}
              onChange={(e) => setLookup(e.target.value)}
              placeholder="Look up a TikTok username…"
              className="pl-9"
            />
          </div>
          <Button type="submit" variant="secondary" disabled={lookupLoading}>
            {lookupLoading ? "Looking up…" : "Look up"}
          </Button>
        </form>
        {lookupError && <p className="mt-2 text-xs text-signal-red">{lookupError}</p>}
      </Card>

      <div className="flex flex-wrap items-center gap-3">
        <Select value={bucket} onChange={(e) => setBucket(Number(e.target.value))}>
          {FOLLOWER_BUCKETS.map((f, i) => (
            <option key={f.label} value={i}>{f.label}</option>
          ))}
        </Select>
        <Select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
          {SORT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>Sort by {o.label}</option>
          ))}
        </Select>
      </div>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && <EmptyBlock message="No creators in this range yet — scan a niche first." />}

      {data && data.items.length > 0 && (
        <Table>
          <Thead>
            <Tr>
              <Th>Creator</Th>
              <Th>Followers</Th>
              <Th>Median views</Th>
              <Th>P90</Th>
              <Th>Viral rate</Th>
              <Th>1M+ rate</Th>
              <Th>Views/follower</Th>
              <Th>Score</Th>
            </Tr>
          </Thead>
          <tbody>
            {data.items.map((c) => (
              <Tr key={c.creator_id}>
                <Td>
                  <Link href={`/creators/${encodeURIComponent(c.creator_id)}`} className="font-medium text-base-text hover:text-accent">
                    @{c.username}
                  </Link>
                  {c.is_hidden_winner && (
                    <Badge tone="violet" className="ml-2">
                      <Gem size={11} /> Hidden
                    </Badge>
                  )}
                </Td>
                <Td>{formatExact(c.followers)}</Td>
                <Td>{formatExact(c.median_views)}</Td>
                <Td>{formatExact(c.p90_views)}</Td>
                <Td>{formatPercent(c.viral_video_rate)}</Td>
                <Td>{formatPercent(c.million_view_rate)}</Td>
                <Td>{formatMultiple(c.views_per_follower_avg)}</Td>
                <Td className="font-semibold text-accent">{c.small_creator_virality_score.toFixed(0)}</Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  );
}
