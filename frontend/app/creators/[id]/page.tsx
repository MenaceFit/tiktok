"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { BadgeCheck, ExternalLink } from "lucide-react";
import { api } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { LoadingBlock, ErrorBlock } from "@/components/state-views";
import { formatExact, formatMultiple, formatPercent, titleCase } from "@/lib/utils";

export default function CreatorDetailPage() {
  const params = useParams<{ id: string }>();
  const { data: creator, loading, error } = useApiData(() => api.getCreator(decodeURIComponent(params.id)), [params.id]);

  if (loading) return <LoadingBlock label="Loading creator…" />;
  if (error) return <ErrorBlock message={error} />;
  if (!creator) return null;

  const m = creator.metrics;

  return (
    <div className="space-y-6">
      <Card className="p-6">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-bold text-base-text">@{creator.username}</h1>
          {creator.verified && <BadgeCheck size={18} className="text-signal-cyan" />}
          {m?.is_hidden_winner && <Badge tone="violet">Hidden winner</Badge>}
        </div>
        {creator.bio && <p className="mt-1 text-sm text-base-muted">{creator.bio}</p>}
        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <Stat label="Followers" value={formatExact(creator.followers)} />
          <Stat label="Videos" value={formatExact(creator.videos_count)} />
          <Stat label="Total likes" value={formatExact(creator.likes_total)} />
          <Stat label="Primary niche" value={creator.primary_niche || "—"} />
        </div>
      </Card>

      {m && (
        <Card>
          <CardHeader>
            <CardTitle>Computed Metrics</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <Stat label="Median views" value={formatExact(m.median_views)} />
            <Stat label="P90 views" value={formatExact(m.p90_views)} />
            <Stat label="Viral video rate" value={formatPercent(m.viral_video_rate)} />
            <Stat label="Million-view rate" value={formatPercent(m.million_view_rate)} />
            <Stat label="Views / follower (avg)" value={formatMultiple(m.views_per_follower_avg)} />
            <Stat label="Small Creator Virality Score" value={m.small_creator_virality_score.toFixed(0)} />
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Recent Videos</CardTitle>
        </CardHeader>
        <CardContent className="px-0 pb-0 pt-0">
          <Table>
            <Thead>
              <Tr>
                <Th>Caption</Th>
                <Th>Views</Th>
                <Th>Format</Th>
                <Th>Hook</Th>
                <Th>Posted</Th>
                <Th></Th>
              </Tr>
            </Thead>
            <tbody>
              {creator.recent_videos.map((v) => (
                <Tr key={v.video_id}>
                  <Td className="max-w-sm whitespace-normal text-xs text-base-muted">{v.caption || "—"}</Td>
                  <Td className="font-semibold">{formatExact(v.views)}</Td>
                  <Td>{v.format ? titleCase(v.format) : "—"}</Td>
                  <Td>{v.hook_type ? titleCase(v.hook_type) : "—"}</Td>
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
        </CardContent>
      </Card>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[11px] text-base-muted">{label}</div>
      <div className="text-lg font-bold text-base-text">{value}</div>
    </div>
  );
}
