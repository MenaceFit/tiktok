"use client";

import { useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/input";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { Button } from "@/components/ui/button";
import { formatExact, formatMultiple, formatPercent, titleCase } from "@/lib/utils";

const VIEW_TIERS = [
  { label: "Any views", value: "" },
  { label: "100K+", value: "100000" },
  { label: "500K+", value: "500000" },
  { label: "1M+", value: "1000000" },
  { label: "5M+", value: "5000000" },
  { label: "10M+", value: "10000000" },
];

const FOLLOWER_TIERS = [
  { label: "Any followers", min: "", max: "" },
  { label: "< 10K", min: "", max: "10000" },
  { label: "10K - 50K", min: "10000", max: "50000" },
  { label: "50K - 250K", min: "50000", max: "250000" },
  { label: "250K+", min: "250000", max: "" },
];

const DATE_WINDOWS = [
  { label: "Any time", value: "" },
  { label: "Last 24h", value: "24h" },
  { label: "Last 7 days", value: "7d" },
  { label: "Last 30 days", value: "30d" },
  { label: "Last 90 days", value: "90d" },
  { label: "Last 6 months", value: "6 months" },
  { label: "Last year", value: "1 year" },
];

export default function ExplorePage() {
  const [minViews, setMinViews] = useState("");
  const [followerTier, setFollowerTier] = useState(1);
  const [dateWindow, setDateWindow] = useState("");
  const [sortBy, setSortBy] = useState("views");
  const [offset, setOffset] = useState(0);
  const limit = 20;

  const tier = FOLLOWER_TIERS[followerTier];
  const { data, loading, error } = useApiData(
    () =>
      api.listVideos({
        min_views: minViews || undefined,
        min_followers: tier.min || undefined,
        max_followers: tier.max || undefined,
        date_window: dateWindow || undefined,
        sort_by: sortBy,
        limit,
        offset,
      }),
    [minViews, followerTier, dateWindow, sortBy, offset]
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-base-text">Video Explorer</h1>
        <p className="mt-1 text-sm text-base-muted">
          Filter across every video collected so far — sorted by whatever signal matters to you, not just raw views.
        </p>
      </div>

      <Card className="flex flex-wrap gap-3 p-4">
        <FilterField label="Views">
          <Select value={minViews} onChange={(e) => { setMinViews(e.target.value); setOffset(0); }}>
            {VIEW_TIERS.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </Select>
        </FilterField>
        <FilterField label="Followers">
          <Select value={followerTier} onChange={(e) => { setFollowerTier(Number(e.target.value)); setOffset(0); }}>
            {FOLLOWER_TIERS.map((t, i) => (
              <option key={t.label} value={i}>{t.label}</option>
            ))}
          </Select>
        </FilterField>
        <FilterField label="Date">
          <Select value={dateWindow} onChange={(e) => { setDateWindow(e.target.value); setOffset(0); }}>
            {DATE_WINDOWS.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </Select>
        </FilterField>
        <FilterField label="Sort by">
          <Select value={sortBy} onChange={(e) => { setSortBy(e.target.value); setOffset(0); }}>
            <option value="views">Views</option>
            <option value="posted_at">Most recent</option>
            <option value="engagement_rate">Engagement rate</option>
            <option value="viral_multiple">Viral multiple</option>
          </Select>
        </FilterField>
      </Card>

      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {data && data.items.length === 0 && <EmptyBlock message="No videos match these filters yet." />}

      {data && data.items.length > 0 && (
        <>
          <Table>
            <Thead>
              <Tr>
                <Th>Creator</Th>
                <Th>Niche</Th>
                <Th>Views</Th>
                <Th>Viral multiple</Th>
                <Th>Engagement</Th>
                <Th>Format</Th>
                <Th>Hook</Th>
                <Th>Velocity</Th>
                <Th>Posted</Th>
                <Th></Th>
              </Tr>
            </Thead>
            <tbody>
              {data.items.map((v) => (
                <Tr key={v.video_id}>
                  <Td>
                    <div className="font-medium text-base-text">@{v.creator}</div>
                    <div className="text-xs text-base-muted">{formatExact(v.followers)} followers</div>
                  </Td>
                  <Td className="text-xs text-base-muted">{v.niche || "—"}</Td>
                  <Td className="font-semibold">{formatExact(v.views)}</Td>
                  <Td>
                    <span className={v.is_outlier ? "font-semibold text-signal-red" : ""}>
                      {formatMultiple(v.viral_multiple)}
                    </span>
                    {v.is_outlier && (
                      <Badge tone="red" className="ml-2">
                        Outlier
                      </Badge>
                    )}
                  </Td>
                  <Td>{formatPercent(v.engagement_rate, 2)}</Td>
                  <Td>{v.format ? titleCase(v.format) : "—"}</Td>
                  <Td>{v.hook_type ? titleCase(v.hook_type) : "—"}</Td>
                  <Td>{v.velocity_category && <Badge tone="accent">{titleCase(v.velocity_category)}</Badge>}</Td>
                  <Td className="text-xs text-base-muted">{new Date(v.posted_at).toLocaleDateString()}</Td>
                  <Td>
                    {v.url && (
                      <Link href={v.url} target="_blank" className="text-base-muted hover:text-accent">
                        <ExternalLink size={14} />
                      </Link>
                    )}
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>

          <div className="flex items-center justify-between text-xs text-base-muted">
            <span>
              Showing {offset + 1}-{Math.min(offset + limit, data.total)} of {formatExact(data.total)}
            </span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - limit))}>
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={offset + limit >= data.total}
                onClick={() => setOffset(offset + limit)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function FilterField({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <div className="text-[11px] text-base-muted">{label}</div>
      {children}
    </div>
  );
}
