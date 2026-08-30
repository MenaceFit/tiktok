"use client";

import { Gem } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, Td, Th, Thead, Tr } from "@/components/ui/table";
import { OpportunityRadar } from "@/components/charts/opportunity-radar";
import { DistributionBar } from "@/components/charts/distribution-bar";
import { EmptyBlock } from "@/components/state-views";
import { formatExact, formatMultiple, formatPercent, titleCase } from "@/lib/utils";
import type { NicheReport } from "@/lib/types";

const CERTAINTY_TONE = { observed: "green", estimated: "amber", inferred: "cyan", unknown: "neutral" } as const;

export function OverviewTab({ report }: { report: NicheReport }) {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Opportunity Components</CardTitle>
          </CardHeader>
          <CardContent>
            <OpportunityRadar components={report.opportunity_components.components} />
            {report.opportunity_components.missing.length > 0 && (
              <p className="mt-2 text-xs text-base-muted">
                Excluded (insufficient data, weights renormalized): {report.opportunity_components.missing.map(titleCase).join(", ")}
              </p>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Views Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <DistributionBar
              median={report.virality.median_views}
              p90={report.virality.p90}
              p95={report.virality.p95}
              p99={report.virality.p99}
              max={report.virality.max_views}
            />
            <p className="mt-2 text-xs text-base-muted">
              Medians and percentiles, not the mean — a handful of mega-viral videos never gets to define the
              niche.
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatTile label="Viral video rate (100k+)" value={formatPercent(report.virality.viral_video_rate)} />
        <StatTile label="Million-view rate" value={formatPercent(report.virality.million_view_rate)} />
        <StatTile label="Growth" value={report.growth.rate !== null ? formatPercent(report.growth.rate) : "Insufficient data"} />
        <StatTile label="Competition advantage" value={report.competition.advantage_score.toFixed(0)} />
      </div>

      {report.warnings.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Data Quality Notes</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {report.warnings.map((w, i) => (
              <div key={i} className="flex items-start gap-2 text-xs text-base-muted">
                <Badge tone={w.severity === "warning" ? "amber" : "neutral"} className="mt-0.5 shrink-0">
                  {w.kind.replace(/_/g, " ")}
                </Badge>
                <span>{w.message}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export function SmallCreatorsTab({ report }: { report: NicheReport }) {
  const proof = report.small_creator_success.proof;
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatTile label="10k-50k creators analyzed" value={formatExact(report.small_creator_success.small_creators_count)} />
        <StatTile
          label="…with a 1M+ video"
          value={formatExact(report.small_creator_success.small_creators_with_1m_video)}
        />
        <StatTile label="Small Creator Success score" value={report.small_creator_success.score.toFixed(0)} />
        <StatTile label="Trend stability" value={report.growth.trend_stability_score.toFixed(0)} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Small Creator Proof (10k-50k followers)</CardTitle>
        </CardHeader>
        <CardContent className="px-0 pb-0 pt-0">
          {proof.length === 0 ? (
            <div className="px-5 pb-5">
              <EmptyBlock message="No 10k-50k creators surfaced in this sample yet." />
            </div>
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Creator</Th>
                  <Th>Followers</Th>
                  <Th>Median views</Th>
                  <Th>P90</Th>
                  <Th>Viral rate</Th>
                  <Th>1M+ rate</Th>
                  <Th>Score</Th>
                  <Th></Th>
                </Tr>
              </Thead>
              <tbody>
                {proof.map((c) => (
                  <Tr key={c.username}>
                    <Td className="font-medium">@{c.username}</Td>
                    <Td>{formatExact(c.followers)}</Td>
                    <Td>{formatExact(c.median_views)}</Td>
                    <Td>{formatExact(c.p90_views)}</Td>
                    <Td>{formatPercent(c.viral_video_rate)}</Td>
                    <Td>{formatPercent(c.million_view_rate)}</Td>
                    <Td className="font-semibold text-accent">{c.small_creator_virality_score.toFixed(0)}</Td>
                    <Td>
                      {c.is_hidden_winner && (
                        <Badge tone="violet">
                          <Gem size={11} /> Hidden winner
                        </Badge>
                      )}
                    </Td>
                  </Tr>
                ))}
              </tbody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export function ContentTab({ report }: { report: NicheReport }) {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <RankedList title="Best Formats" items={report.best_formats} />
        <RankedList title="Best Hooks" items={report.best_hooks} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Top Sub-Niches (unsupervised clustering)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {report.content_depth.top_sub_niches.length === 0 ? (
            <EmptyBlock message="Not enough videos yet to cluster into sub-niches." />
          ) : (
            report.content_depth.top_sub_niches.map((c) => (
              <div key={c.label} className="flex items-center justify-between rounded-xl bg-base-panel2 px-4 py-3">
                <div>
                  <div className="text-sm font-medium text-base-text">{c.label}</div>
                  <div className="text-xs text-base-muted">{c.top_terms.slice(0, 5).join(", ")}</div>
                </div>
                <div className="text-right text-xs text-base-muted">
                  <div className="font-semibold text-base-text">{formatExact(c.video_count)} videos</div>
                  <div>median {formatExact(c.median_views)} views</div>
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Detected Patterns (format × hook × duration)</CardTitle>
        </CardHeader>
        <CardContent className="px-0 pb-0 pt-0">
          {report.detected_patterns.length === 0 ? (
            <div className="px-5 pb-5">
              <EmptyBlock message="No format/hook combination cleared the minimum sample size yet." />
            </div>
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Format</Th>
                  <Th>Hook</Th>
                  <Th>Duration</Th>
                  <Th>Sample</Th>
                  <Th>Median views</Th>
                  <Th>Lift vs. niche median</Th>
                </Tr>
              </Thead>
              <tbody>
                {report.detected_patterns.map((p, i) => (
                  <Tr key={i}>
                    <Td>{titleCase(p.format)}</Td>
                    <Td>{titleCase(p.hook_type)}</Td>
                    <Td>{p.duration_bucket}s</Td>
                    <Td>{p.sample_size}</Td>
                    <Td>{formatExact(p.median_views)}</Td>
                    <Td className={p.lift_vs_niche_median >= 1 ? "text-signal-green" : "text-signal-red"}>
                      {formatMultiple(p.lift_vs_niche_median)}
                    </Td>
                  </Tr>
                ))}
              </tbody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Top Hashtags</CardTitle>
        </CardHeader>
        <CardContent className="px-0 pb-0 pt-0">
          <Table>
            <Thead>
              <Tr>
                <Th>Hashtag</Th>
                <Th>Videos</Th>
                <Th>Creators</Th>
                <Th>Median views</Th>
                <Th>Competition</Th>
                <Th>Small creator perf.</Th>
                <Th>Opportunity</Th>
              </Tr>
            </Thead>
            <tbody>
              {report.top_hashtags.map((h) => (
                <Tr key={h.tag}>
                  <Td className="font-medium">{h.tag}</Td>
                  <Td>{formatExact(h.videos_count)}</Td>
                  <Td>{formatExact(h.creators_count)}</Td>
                  <Td>{formatExact(h.median_views)}</Td>
                  <Td>{h.competition_score.toFixed(0)}</Td>
                  <Td>{h.small_creator_performance.toFixed(0)}</Td>
                  <Td className="font-semibold text-accent">{h.opportunity_score.toFixed(0)}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Content Ideas</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="mb-3 text-xs text-base-muted">
            Principles recombined from observed sub-niches, formats and hooks — never a copy of any specific video.
          </p>
          <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {report.content_ideas.map((idea, i) => (
              <li key={i} className="rounded-lg bg-base-panel2 px-3 py-2 text-sm text-base-text">
                {idea}
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}

export function MonetizationTab({ report }: { report: NicheReport }) {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        <StatTile label="Overall monetization score" value={report.monetization.overall_score.toFixed(0)} />
        <StatTile label="Content repeatability" value={report.content_depth.score.toFixed(0)} />
        <StatTile label="Competition advantage" value={report.competition.advantage_score.toFixed(0)} />
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Monetization Fit by Model</CardTitle>
        </CardHeader>
        <CardContent className="px-0 pb-0 pt-0">
          <Table>
            <Thead>
              <Tr>
                <Th>Model</Th>
                <Th>Fit score</Th>
                <Th>Certainty</Th>
                <Th>Rationale</Th>
              </Tr>
            </Thead>
            <tbody>
              {report.monetization.models.map((m) => (
                <Tr key={m.model_type}>
                  <Td className="font-medium">{titleCase(m.model_type)}</Td>
                  <Td className="font-semibold text-accent">{m.fit_score.toFixed(0)}</Td>
                  <Td>
                    <Badge tone={CERTAINTY_TONE[m.certainty]}>{titleCase(m.certainty)}</Badge>
                  </Td>
                  <Td className="max-w-md whitespace-normal text-xs text-base-muted">{m.rationale}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function RankedList({ items, title }: { items: { name: string; count: number; median_views: number }[]; title: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {items.length === 0 ? (
          <EmptyBlock message="Not enough samples yet." />
        ) : (
          items.map((item, i) => (
            <div key={item.name} className="flex items-center justify-between text-sm">
              <span className="text-base-text">
                <span className="mr-2 text-base-muted">{i + 1}.</span>
                {titleCase(item.name)}
              </span>
              <span className="text-xs text-base-muted">
                {item.count} videos · median {formatExact(item.median_views)}
              </span>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

function StatTile({ label, value }: { label: string; value: string }) {
  return (
    <Card className="px-4 py-3">
      <div className="text-[11px] text-base-muted">{label}</div>
      <div className="mt-1 text-lg font-bold text-base-text">{value}</div>
    </Card>
  );
}
