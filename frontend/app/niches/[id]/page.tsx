"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { Bookmark, Download, Sparkles } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScoreRing } from "@/components/score-ring";
import { ConfidenceBadge } from "@/components/confidence-badge";
import { Tabs } from "@/components/ui/tabs";
import { LoadingBlock, ErrorBlock } from "@/components/state-views";
import { titleCase } from "@/lib/utils";
import { OverviewTab, SmallCreatorsTab, ContentTab, MonetizationTab } from "./sections";
import type { AiAnalysis } from "@/lib/types";

export default function NicheDetailPage() {
  const params = useParams<{ id: string }>();
  const nicheId = Number(params.id);
  const { data: report, loading, error } = useApiData(() => api.getNiche(nicheId), [nicheId]);

  const [watching, setWatching] = useState(false);
  const [ai, setAi] = useState<AiAnalysis | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  async function handleWatch() {
    setWatching(true);
    try {
      await api.watchNiche(nicheId);
      setActionMessage("Added to watchlist.");
    } catch (err) {
      setActionMessage(err instanceof ApiError ? err.message : "Failed to add to watchlist.");
    } finally {
      setWatching(false);
    }
  }

  async function handleAiAnalysis() {
    setAiLoading(true);
    try {
      const full = await api.getReport(nicheId, true);
      setAi(full.ai_analysis ?? null);
    } catch (err) {
      setActionMessage(err instanceof ApiError ? err.message : "AI analysis failed.");
    } finally {
      setAiLoading(false);
    }
  }

  if (loading) return <LoadingBlock label="Loading niche report…" />;
  if (error) return <ErrorBlock message={error} />;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <Card className="p-6">
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <ScoreRing score={report.opportunity_score} size={84} label="Score" />
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold text-base-text">{report.niche.name}</h1>
                {report.niche.category && <Badge tone="accent">{report.niche.category}</Badge>}
                <Badge tone="neutral">{titleCase(report.market_status)}</Badge>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-base-muted">
                <span>
                  {report.dataset.creators_analyzed.toLocaleString()} creators · {report.dataset.videos_analyzed.toLocaleString()} videos
                </span>
                <ConfidenceBadge label={report.confidence.label} score={report.confidence.score} />
              </div>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" size="sm" onClick={handleWatch} disabled={watching}>
              <Bookmark size={14} /> Watch
            </Button>
            <Button variant="secondary" size="sm" onClick={handleAiAnalysis} disabled={aiLoading}>
              <Sparkles size={14} /> {aiLoading ? "Analyzing…" : "AI analysis"}
            </Button>
            <ExportMenu nicheId={nicheId} />
          </div>
        </div>
        {actionMessage && <p className="mt-3 text-xs text-base-muted">{actionMessage}</p>}
      </Card>

      {ai && <AiAnalysisCard ai={ai} />}

      <Tabs
        tabs={[
          { key: "overview", label: "Overview", content: <OverviewTab report={report} /> },
          { key: "small-creators", label: "Small Creators", content: <SmallCreatorsTab report={report} /> },
          { key: "content", label: "Content & Formats", content: <ContentTab report={report} /> },
          { key: "monetization", label: "Monetization", content: <MonetizationTab report={report} /> },
        ]}
      />
    </div>
  );
}

function AiAnalysisCard({ ai }: { ai: AiAnalysis }) {
  if (!ai.available) {
    return (
      <Card className="p-5 text-sm text-base-muted">
        {ai.reason || "AI analysis is unavailable."}
      </Card>
    );
  }
  return (
    <Card className="space-y-4 p-5">
      <div className="flex items-center gap-2 text-sm font-semibold text-accent">
        <Sparkles size={16} /> Claude Qualitative Analysis
      </div>
      {ai.narrative && <p className="text-sm text-base-text">{ai.narrative}</p>}
      {ai.why && <AiBlock title="Why" text={ai.why} />}
      {ai.what && <AiBlock title="What" text={ai.what} />}
      {ai.how && <AiBlock title="How" text={ai.how} />}
      {ai.monetization && <AiBlock title="Monetization" text={ai.monetization} />}
      {ai.content_opportunity && <AiBlock title="Content Opportunity" text={ai.content_opportunity} />}
      {ai.risks && ai.risks.length > 0 && (
        <div>
          <div className="text-xs font-semibold uppercase tracking-wide text-base-muted">Risks</div>
          <ul className="mt-1 list-inside list-disc text-sm text-base-text">
            {ai.risks.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}
      {ai.confidence_note && <p className="text-xs italic text-base-muted">{ai.confidence_note}</p>}
    </Card>
  );
}

function AiBlock({ title, text }: { title: string; text: string }) {
  return (
    <div>
      <div className="text-xs font-semibold uppercase tracking-wide text-base-muted">{title}</div>
      <p className="mt-1 text-sm text-base-text">{text}</p>
    </div>
  );
}

function ExportMenu({ nicheId }: { nicheId: number }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <Button variant="secondary" size="sm" onClick={() => setOpen((o) => !o)}>
        <Download size={14} /> Export
      </Button>
      {open && (
        <div className="absolute right-0 z-10 mt-1 w-36 overflow-hidden rounded-xl border border-base-border bg-base-panel shadow-card">
          {["json", "csv", "excel", "pdf"].map((fmt) => (
            <a
              key={fmt}
              href={api.exportUrl(nicheId, fmt)}
              className="block px-3 py-2 text-sm text-base-muted hover:bg-white/5 hover:text-base-text"
              onClick={() => setOpen(false)}
            >
              {fmt.toUpperCase()}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
