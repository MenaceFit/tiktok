"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatNumber } from "@/lib/utils";

export function DistributionBar({
  median,
  p90,
  p95,
  p99,
  max,
}: {
  median: number;
  p90: number;
  p95: number;
  p99: number;
  max: number;
}) {
  const data = [
    { name: "Median", value: median },
    { name: "P90", value: p90 },
    { name: "P95", value: p95 },
    { name: "P99", value: p99 },
    { name: "Max", value: max },
  ];

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#242832" vertical={false} />
        <XAxis dataKey="name" tick={{ fill: "#8b93a3", fontSize: 12 }} axisLine={{ stroke: "#242832" }} />
        <YAxis
          tick={{ fill: "#8b93a3", fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => formatNumber(v)}
          width={48}
        />
        <Tooltip
          formatter={(value) => formatNumber(Number(value))}
          contentStyle={{ background: "#12141a", border: "1px solid #242832", borderRadius: 12, fontSize: 12 }}
          labelStyle={{ color: "#e6e8ec" }}
        />
        <Bar dataKey="value" fill="#ff5d3a" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
