"use client";

import { useState } from "react";
import { Bell, Settings as SettingsIcon, Trash2 } from "lucide-react";
import { API_BASE, api, ApiError } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { LoadingBlock, ErrorBlock, EmptyBlock } from "@/components/state-views";

export default function SettingsPage() {
  const { data: health } = useApiData(() => api.health(), []);
  const { data: niches } = useApiData(() => api.listNiches({ limit: 100 }), []);
  const { data: alerts, loading, error, refetch } = useApiData(() => api.listAlerts(), []);

  const [name, setName] = useState("");
  const [ruleType, setRuleType] = useState("threshold_breakout");
  const [minViews, setMinViews] = useState("1000000");
  const [maxFollowers, setMaxFollowers] = useState("50000");
  const [growthPct, setGrowthPct] = useState("30");
  const [nicheId, setNicheId] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [checkResult, setCheckResult] = useState<string | null>(null);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    const params =
      ruleType === "threshold_breakout"
        ? { min_views: Number(minViews), max_followers: Number(maxFollowers) }
        : { growth_threshold_pct: Number(growthPct) };
    try {
      await api.createAlert({
        name: name || (ruleType === "threshold_breakout" ? "Breakout alert" : "Growth alert"),
        rule_type: ruleType,
        params,
        niche_id: nicheId ? Number(nicheId) : undefined,
      });
      setName("");
      refetch();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Failed to create alert.");
    }
  }

  async function handleCheckNow() {
    setChecking(true);
    setCheckResult(null);
    try {
      const result = await api.checkAlerts();
      setCheckResult(`${result.new_events} new event(s) fired.`);
      refetch();
    } catch {
      setCheckResult("Check failed.");
    } finally {
      setChecking(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <SettingsIcon size={20} className="text-accent" />
        <h1 className="text-2xl font-bold text-base-text">Settings</h1>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>System</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <Row label="API base URL" value={API_BASE} />
          <Row label="Backend status" value={health ? <Badge tone="green">Connected</Badge> : <Badge tone="red">Unreachable</Badge>} />
          <Row label="Active data provider" value={health?.provider ?? "—"} />
          <p className="pt-2 text-xs text-base-muted">
            Provider, rate limits and sampling thresholds are configured via the backend&apos;s .env — see the README.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bell size={16} className="text-accent" />
            <CardTitle>Alerts</CardTitle>
          </div>
          <Button variant="outline" size="sm" onClick={handleCheckNow} disabled={checking}>
            {checking ? "Checking…" : "Check now"}
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          {checkResult && <p className="text-xs text-base-muted">{checkResult}</p>}

          <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-2">
            <Field label="Name">
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Optional" className="w-40" />
            </Field>
            <Field label="Rule">
              <Select value={ruleType} onChange={(e) => setRuleType(e.target.value)}>
                <option value="threshold_breakout">Video breaks a threshold</option>
                <option value="niche_growth">Niche growth crosses %</option>
              </Select>
            </Field>
            <Field label="Niche">
              <Select value={nicheId} onChange={(e) => setNicheId(e.target.value)}>
                <option value="">Any niche</option>
                {niches?.items.map((n) => (
                  <option key={n.id} value={n.id}>{n.name}</option>
                ))}
              </Select>
            </Field>
            {ruleType === "threshold_breakout" ? (
              <>
                <Field label="Min views">
                  <Input value={minViews} onChange={(e) => setMinViews(e.target.value)} className="w-32" />
                </Field>
                <Field label="Max followers">
                  <Input value={maxFollowers} onChange={(e) => setMaxFollowers(e.target.value)} className="w-32" />
                </Field>
              </>
            ) : (
              <Field label="Growth % threshold">
                <Input value={growthPct} onChange={(e) => setGrowthPct(e.target.value)} className="w-28" />
              </Field>
            )}
            <Button type="submit" size="sm">Create alert</Button>
          </form>
          {formError && <ErrorBlock message={formError} />}

          {loading && <LoadingBlock />}
          {error && <ErrorBlock message={error} />}
          {alerts && alerts.items.length === 0 && <EmptyBlock message="No alerts configured yet." />}

          <div className="space-y-2">
            {alerts?.items.map((a) => (
              <div key={a.id} className="flex items-center justify-between rounded-lg bg-base-panel2 px-3 py-2 text-xs">
                <div>
                  <div className="font-medium text-base-text">{a.name}</div>
                  <div className="text-base-muted">
                    {a.rule_type} · triggered {a.trigger_count}x
                    {!a.active && " · inactive"}
                  </div>
                </div>
                <button
                  onClick={async () => {
                    await api.deleteAlert(a.id);
                    refetch();
                  }}
                  className="text-base-muted hover:text-signal-red"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between border-b border-base-border py-2 last:border-0">
      <span className="text-base-muted">{label}</span>
      <span className="font-medium text-base-text">{value}</span>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <div className="text-[11px] text-base-muted">{label}</div>
      {children}
    </div>
  );
}
