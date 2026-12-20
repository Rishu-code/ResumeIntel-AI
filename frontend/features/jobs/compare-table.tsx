"use client";

import type { CompareRow } from "@/types/jobs";

const EXPERIENCE_LABELS: Record<string, string> = {
  met: "Meets requirement",
  missing: "Below requirement",
  uncertain: "Cannot verify",
  not_requested: "Not requested",
};

/** Ranked comparison. Scores are textual match estimates, ordered best first. */
export function CompareTable({ rows }: { rows: CompareRow[] }) {
  return (
    <div className="flex flex-col gap-3">
      <p className="text-muted-foreground text-sm">
        Scores are textual match estimates from fixed rules. They are not hiring probabilities.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead className="text-muted-foreground border-b">
            <tr>
              <th className="py-2 pr-3 font-medium">Job</th>
              <th className="py-2 pr-3 font-medium">Estimate</th>
              <th className="py-2 pr-3 font-medium">Missing required skills</th>
              <th className="py-2 pr-3 font-medium">Experience</th>
              <th className="py-2 font-medium">Improvement opportunities</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.job_id} className="border-b align-top">
                <td className="py-3 pr-3">
                  <span className="font-medium">{row.job_title}</span>
                  {row.company ? (
                    <span className="text-muted-foreground block">{row.company}</span>
                  ) : null}
                </td>
                <td className="py-3 pr-3 tabular-nums">
                  {row.score === null ? "Not scored" : `${Math.round(row.score)} / 100`}
                </td>
                <td className="py-3 pr-3">
                  {row.missing_required_skills.length === 0
                    ? "None"
                    : `${row.missing_required_skills.length}: ${row.missing_required_skills.join(", ")}`}
                </td>
                <td className="py-3 pr-3">{EXPERIENCE_LABELS[row.experience_alignment] ?? "—"}</td>
                <td className="py-3">
                  <ul className="list-disc pl-4">
                    {row.improvement_opportunities.slice(0, 3).map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
