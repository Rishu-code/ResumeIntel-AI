"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { IssueSeverity } from "@/types/analysis";

export const CATEGORY_LABELS: Record<string, string> = {
  ats_compatibility: "ATS compatibility",
  skills: "Skills",
  experience: "Experience",
  keywords: "Keywords",
  achievements: "Achievements",
  formatting: "Formatting",
  grammar: "Grammar",
  completeness: "Completeness",
};

export const SEVERITY_COLOURS: Record<Exclude<IssueSeverity, "passed">, string> = {
  critical: "#dc2626",
  high: "#ea580c",
  medium: "#ca8a04",
  low: "#2563eb",
};

/** Radar chart of category scores. The same numbers are shown as text next to it. */
export function CategoryRadar({ scores }: { scores: { label: string; score: number }[] }) {
  const summary = scores.map((s) => `${s.label} ${Math.round(s.score)}`).join(", ");
  return (
    <div role="img" aria-label={`Category scores: ${summary}`} className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={scores} outerRadius="70%">
          <PolarGrid />
          <PolarAngleAxis dataKey="label" tick={{ fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          <Radar dataKey="score" stroke="#2563eb" fill="#2563eb" fillOpacity={0.25} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SeverityDonut({
  counts,
}: {
  counts: Record<Exclude<IssueSeverity, "passed">, number>;
}) {
  const keys = Object.keys(SEVERITY_COLOURS) as (keyof typeof SEVERITY_COLOURS)[];
  const data = keys.map((key) => ({ name: key, value: counts[key] ?? 0 }));
  const total = data.reduce((sum, d) => sum + d.value, 0);
  const summary = data.map((d) => `${d.name} ${d.value}`).join(", ");
  const shown = total ? data : [{ name: "none", value: 1 }];
  return (
    <div role="img" aria-label={`Open issues by severity: ${summary}`} className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={shown} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="80%">
            {shown.map((d) => (
              <Cell
                key={d.name}
                fill={total ? SEVERITY_COLOURS[d.name as keyof typeof SEVERITY_COLOURS] : "#e5e7eb"}
              />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ScoreHistoryLine({ points }: { points: { label: string; overall: number }[] }) {
  const summary = points.map((p) => `${p.label}: ${p.overall}`).join("; ");
  return (
    <div role="img" aria-label={`Overall score over time. ${summary}`} className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Line type="monotone" dataKey="overall" stroke="#2563eb" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ActivityBars({ days }: { days: { date: string; analyses: number }[] }) {
  const total = days.reduce((sum, d) => sum + d.analyses, 0);
  return (
    <div role="img" aria-label={`Analyses in the last 30 days: ${total}`} className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={days}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="date" tick={{ fontSize: 10 }} hide />
          <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Bar dataKey="analyses" fill="#2563eb" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
