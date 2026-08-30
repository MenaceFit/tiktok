import Link from "next/link";
import { Gem, TrendingUp } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScoreRing } from "@/components/score-ring";
import { formatExact, formatPercent, titleCase } from "@/lib/utils";
import type { NicheSummary } from "@/lib/types";

export function NicheCard({ niche }: { niche: NicheSummary }) {
  return (
    <Link href={`/niches/${niche.id}`}>
      <Card className="group h-full transition-colors hover:border-accent/40">
        <div className="flex items-start justify-between gap-3 px-5 pt-5">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-base-text group-hover:text-accent">{niche.name}</h3>
              {niche.is_hidden_opportunity && (
                <Badge tone="violet">
                  <Gem size={11} /> Hidden
                </Badge>
              )}
            </div>
            {niche.category && <p className="mt-0.5 text-xs text-base-muted">{niche.category}</p>}
          </div>
          <ScoreRing score={niche.opportunity_score} size={52} />
        </div>
        <div className="grid grid-cols-2 gap-3 px-5 pb-5 pt-4 text-xs">
          <Stat label="Videos analyzed" value={formatExact(niche.videos_analyzed)} />
          <Stat label="Creators analyzed" value={formatExact(niche.creators_analyzed)} />
          <Stat label="Million-view rate" value={formatPercent(niche.million_view_rate)} />
          <Stat label="Small creator score" value={niche.small_creator_success_score.toFixed(0)} />
        </div>
        <div className="flex items-center justify-between border-t border-base-border px-5 py-3">
          <span className="text-[11px] text-base-muted">{titleCase(niche.confidence_label)} confidence</span>
          {niche.growth_rate !== null && niche.growth_rate > 0.1 && (
            <span className="flex items-center gap-1 text-[11px] text-signal-green">
              <TrendingUp size={12} /> {formatPercent(niche.growth_rate)}
            </span>
          )}
        </div>
      </Card>
    </Link>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[11px] text-base-muted">{label}</div>
      <div className="font-semibold text-base-text">{value}</div>
    </div>
  );
}
