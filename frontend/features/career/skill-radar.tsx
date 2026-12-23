import type { RadarPoint } from "@/types/learning-plan";

const MAX_AXES = 12;
const SIZE = 280;
const RADIUS = 100;

function polar(index: number, total: number, scale: number): { x: number; y: number } {
  const angle = -Math.PI / 2 + (index * 2 * Math.PI) / total;
  return {
    x: SIZE / 2 + Math.cos(angle) * RADIUS * scale,
    y: SIZE / 2 + Math.sin(angle) * RADIUS * scale,
  };
}

/**
 * Skill radar: one axis per skill, 0 at the centre and 1 at the rim. Levels come from the matcher's
 * evidence (met 1, transferable 0.5, uncertain 0.25, missing 0). A text list follows for screen
 * readers and anyone who cannot read the chart.
 */
export function SkillRadar({ points }: { points: RadarPoint[] }) {
  if (points.length === 0) {
    return <p className="text-muted-foreground text-sm">No skills to chart yet.</p>;
  }
  const shown = points.slice(0, MAX_AXES);
  const total = shown.length;
  const polygon = shown
    .map((point, i) => {
      const { x, y } = polar(i, total, Math.max(0, Math.min(1, point.level)));
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const summary = shown.map((p) => `${p.skill} ${Math.round(p.level * 100)}%`).join(", ");

  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={`Skill radar: ${summary}`}
        className="h-72 w-72 shrink-0"
      >
        {[0.25, 0.5, 0.75, 1].map((ring) => (
          <polygon
            key={ring}
            points={shown
              .map((_, i) => {
                const { x, y } = polar(i, total, ring);
                return `${x.toFixed(1)},${y.toFixed(1)}`;
              })
              .join(" ")}
            fill="none"
            stroke="currentColor"
            className="text-border"
            strokeWidth={1}
          />
        ))}
        <polygon points={polygon} className="fill-primary/20 stroke-primary" strokeWidth={2} />
        {shown.map((point, i) => {
          const { x, y } = polar(i, total, 1.22);
          return (
            <text
              key={point.skill}
              x={x}
              y={y}
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-current text-[9px]"
            >
              {point.skill}
            </text>
          );
        })}
      </svg>
      <ul className="flex flex-col gap-1 text-sm">
        {shown.map((point) => (
          <li key={point.skill} className="flex justify-between gap-6">
            <span>{point.skill}</span>
            <span className="text-muted-foreground tabular-nums">
              {Math.round(point.level * 100)}%
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
