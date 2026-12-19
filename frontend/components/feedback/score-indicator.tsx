import { cn } from "@/lib/utils";

export type ScoreBand = "strong" | "good" | "fair" | "weak";

/** Maps a 0–100 score to a band. Thresholds are presentation choices, not validated benchmarks. */
export function scoreBand(score: number): ScoreBand {
  if (score >= 80) return "strong";
  if (score >= 60) return "good";
  if (score >= 40) return "fair";
  return "weak";
}

const bandLabel: Record<ScoreBand, string> = {
  strong: "Strong",
  good: "Good",
  fair: "Needs work",
  weak: "Weak",
};

const bandStroke: Record<ScoreBand, string> = {
  strong: "stroke-success",
  good: "stroke-primary",
  fair: "stroke-warning",
  weak: "stroke-error",
};

const bandText: Record<ScoreBand, string> = {
  strong: "text-success-text",
  good: "text-primary",
  fair: "text-warning-text",
  weak: "text-error-text",
};

/** Circular score gauge. The number and band label are text, so colour is never the only signal. */
export function ScoreIndicator({
  score,
  label = "Resume score",
  size = 120,
  className,
}: {
  score: number;
  label?: string;
  size?: number;
  className?: string;
}) {
  const value = Math.min(100, Math.max(0, Math.round(score)));
  const band = scoreBand(value);
  const stroke = 10;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - value / 100);

  return (
    <div
      role="img"
      aria-label={`${label}: ${value} out of 100, ${bandLabel[band]}`}
      className={cn("inline-flex flex-col items-center gap-2", className)}
    >
      <div className="relative" style={{ width: size, height: size }} aria-hidden="true">
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            strokeWidth={stroke}
            className="stroke-muted"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className={cn(bandStroke[band], "transition-[stroke-dashoffset] duration-700")}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-bold tabular-nums">{value}</span>
          <span className="text-muted-foreground text-xs">/ 100</span>
        </div>
      </div>
      <span className={cn("text-sm font-semibold", bandText[band])} aria-hidden="true">
        {bandLabel[band]}
      </span>
    </div>
  );
}
