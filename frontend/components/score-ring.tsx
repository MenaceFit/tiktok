import { scoreTone } from "@/lib/utils";

const TONE_COLOR: Record<string, string> = {
  high: "#3ad68f",
  medium: "#ffb03a",
  low: "#ff5d5d",
};

export function ScoreRing({ score, size = 64, label }: { score: number; size?: number; label?: string }) {
  const stroke = size * 0.1;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference * (1 - clamped / 100);
  const color = TONE_COLOR[scoreTone(score)];

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} stroke="#242832" strokeWidth={stroke} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          fill="none"
          style={{ transition: "stroke-dashoffset 0.6s ease" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center justify-center">
        <span className="font-bold tabular-nums" style={{ fontSize: size * 0.28, color }}>
          {Math.round(clamped)}
        </span>
        {label && <span className="text-[9px] uppercase tracking-wide text-base-muted">{label}</span>}
      </div>
    </div>
  );
}
