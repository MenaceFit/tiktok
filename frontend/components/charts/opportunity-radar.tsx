"use client";

import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer } from "recharts";
import { titleCase } from "@/lib/utils";
import type { OpportunityComponent } from "@/lib/types";

export function OpportunityRadar({ components }: { components: Record<string, OpportunityComponent> }) {
  const data = Object.entries(components).map(([key, comp]) => ({
    subject: titleCase(key),
    value: comp.value,
  }));

  return (
    <ResponsiveContainer width="100%" height={280}>
      <RadarChart data={data} outerRadius="75%">
        <PolarGrid stroke="#242832" />
        <PolarAngleAxis dataKey="subject" tick={{ fill: "#8b93a3", fontSize: 11 }} />
        <Radar dataKey="value" stroke="#ff5d3a" fill="#ff5d3a" fillOpacity={0.35} />
      </RadarChart>
    </ResponsiveContainer>
  );
}
