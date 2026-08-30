"use client";

import { useState } from "react";
import { Camera, LineChart } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";
import { formatExact, formatPercent, titleCase } from "@/lib/utils";

const STATUS_TONE: Record<string, "green" | "amber" | "red" | "neutral"> = {
  exploding: "green",
  growing: "green",
  stable: "amber",
  declining: "red",
  insufficient_data: "neutral",
};

interface TrendSnapshot {
  snapshot_at: string;
  trend_status: string;
  new_creators_count: number;
  new_hashtags: string[];
  new_viral_videos: string[];
  new_sounds: string[];
  new_formats_detected: string[];
  views_total: number;
  views_delta_pct: number | null;
  competition_score: number;
}

export default function TrendsPage() {
  const { data: niches } = useApiData(() => api.listNiches({ limit: 100 }), []);
  const [nicheId, setNicheId] = useState<string>("");
  const [snapping, setSnapping] = useState(false);
  const [snapError, setSnapError] = useState<string | null>(null);

  const { data: history, loading, error, refetch } = useApiData(
    () => (nicheId ? api.trendHistory(Number(nicheId)) : Promise.resolve(null)),
    [nicheId]
  );

  async function takeSnapshot() {
    if (!nicheId) return;
    setSnapping(true);
    setSnapError(null);
    try {
      await api.trendSnapshot(Number(nicheId));
      refetch();
    } catch (err) {
      setSnapError(err instanceof ApiError ? err.message : "Snapshot failed.");
    } finally {
      setSnapping(false);
    }
  }

  const snapshots = (history?.items ?? []) as TrendSnapshot[];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <LineChart size={20} className="text-accent" />
        <div>
          <h1 className="text-2xl font-bold text-base-text">Trend Monitor</h1>
          <p className="mt-1 text-sm text-base-muted">
            Point-in-time snapshots of what&apos;s new in a niche since the last check.
          </p>
        </div>
      </div>

      <Card className="flex flex-wrap items-center gap-3 p-4">
        <Select value={nicheId} onChange={(e) => setNicheId(e.target.value)}>
          <option value="">Select a niche…</option>
          {niches?.items.map((n) => (
            <option key={n.id} value={n.id}>{n.name}</option>
          ))}
        </Select>
        <Button variant="secondary" size="sm" onClick={takeSnapshot} disabled={!nicheId || snapping}>
          <Camera size={14} /> {snapping ? "Recording…" : "Take snapshot"}
        </Button>
      </Card>
      {snapError && <ErrorBlock message={snapError} />}

      {!nicheId && <EmptyBlock message="Pick a niche above to see its trend history." />}
      {loading && <LoadingBlock />}
      {error && <ErrorBlock message={error} />}
      {nicheId && history && snapshots.length === 0 && (
        <EmptyBlock message="No snapshots yet — take the first one above." />
      )}

      <div className="space-y-3">
        {snapshots.map((s, i) => (
          <Card key={i} className="p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-base-muted">{new Date(s.snapshot_at).toLocaleString()}</span>
              <Badge tone={STATUS_TONE[s.trend_status] ?? "neutral"}>{titleCase(s.trend_status)}</Badge>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
              <Stat label="New creators" value={formatExact(s.new_creators_count)} />
              <Stat label="Total views" value={formatExact(s.views_total)} />
              <Stat label="Views change" value={s.views_delta_pct === null ? "—" : formatPercent(s.views_delta_pct)} />
              <Stat label="Competition" value={s.competition_score.toFixed(0)} />
            </div>
            <div className="mt-3 grid grid-cols-1 gap-2 text-xs text-base-muted sm:grid-cols-3">
              <div>
                <span className="font-medium text-base-text">New hashtags: </span>
                {s.new_hashtags.slice(0, 6).join(", ") || "none"}
              </div>
              <div>
                <span className="font-medium text-base-text">New formats: </span>
                {s.new_formats_detected.map(titleCase).join(", ") || "none"}
              </div>
              <div>
                <span className="font-medium text-base-text">New viral videos: </span>
                {s.new_viral_videos.length}
              </div>
            </div>
          </Card>
        ))}
      </div>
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
