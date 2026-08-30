"use client";

import { useState } from "react";
import { Flame, Gem } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/input";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact, formatMultiple, formatPercent, titleCase } from "@/lib/utils";

const LEVEL_TONE = { HIGH: "green", MEDIUM: "amber", LOW: "neutral" } as const;

export default function CaseStudiesPage() {
  const [nicheId, setNicheId] = useState<string>("");
  const { data: niches } = useApiData(() => api.listNiches({ limit: 100 }), []);
  const { data: caseStudies, loading, error } = useApiData(
    () => api.caseStudies({ niche_id: nicheId ? Number(nicheId) : undefined, min_videos: 5, limit: 30 }),
    [nicheId]
  );
  const { data: hiddenWinners } = useApiData(
    () => api.hiddenWinners({ niche_id: nicheId ? Number(nicheId) : undefined, limit: 12 }),
    [nicheId]
  );

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-base-text">Case Studies</h1>
          <p className="mt-1 text-sm text-base-muted">
            10k-50k follower creators who demonstrate a niche can generate organic reach without a large audience.
          </p>
        </div>
        <Select value={nicheId} onChange={(e) => setNicheId(e.target.value)}>
          <option value="">All niches</option>
          {niches?.items.map((n) => (
            <option key={n.id} value={n.id}>{n.name}</option>
          ))}
        </Select>
      </div>

      {hiddenWinners && hiddenWinners.items.length > 0 && (
        <section>
          <div className="mb-3 flex items-center gap-2">
            <Gem size={16} className="text-signal-violet" />
            <h2 className="text-sm font-semibold uppercase tracking-wide text-base-text">Hidden Winners</h2>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {hiddenWinners.items.map((w) => (
              <Card key={w.username} className="p-4">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-base-text">@{w.username}</span>
                  <Badge tone="violet">{formatMultiple(w.follower_multiple)}</Badge>
                </div>
                <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-base-muted">
                  <span>{formatExact(w.followers)} followers</span>
                  <span>{formatExact(w.best_video_views)} best video</span>
                </div>
              </Card>
            ))}
          </div>
        </section>
      )}

      <section>
        <div className="mb-3 flex items-center gap-2">
          <Flame size={16} className="text-accent" />
          <h2 className="text-sm font-semibold uppercase tracking-wide text-base-text">10k-50k Creator Case Studies</h2>
        </div>

        {loading && <LoadingBlock />}
        {error && <ErrorBlock message={error} />}
        {caseStudies && caseStudies.items.length === 0 && (
          <EmptyBlock message="No creators in the 10k-50k range with enough videos yet. Scan a niche first." />
        )}

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {caseStudies?.items.map((cs) => (
            <Card key={cs.creator_id}>
              <CardHeader>
                <CardTitle>@{cs.username}</CardTitle>
                <Badge tone={LEVEL_TONE[cs.opportunity_level]}>{cs.opportunity_level} opportunity</Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-3 gap-3 text-xs">
                  <Stat label="Followers" value={formatExact(cs.followers)} />
                  <Stat label="Median views" value={formatExact(cs.median_views)} />
                  <Stat label="P90" value={formatExact(cs.p90_views)} />
                  <Stat label="Best video" value={formatExact(cs.best_video_views)} />
                  <Stat label="Videos >100k" value={`${cs.videos_above_100k}/${cs.videos_analyzed}`} />
                  <Stat label="Videos >1M" value={`${cs.videos_above_1m}/${cs.videos_analyzed}`} />
                  <Stat label="Viral multiple" value={formatMultiple(cs.viral_multiple)} />
                  <Stat label="Engagement" value={formatPercent(cs.avg_engagement_rate, 2)} />
                  <Stat label="Format" value={cs.dominant_format ? titleCase(cs.dominant_format) : "—"} />
                </div>
                {cs.summary && <p className="mt-3 text-xs text-base-muted">{cs.summary}</p>}
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-base-muted">{label}</div>
      <div className="font-semibold text-base-text">{value}</div>
    </div>
  );
}
