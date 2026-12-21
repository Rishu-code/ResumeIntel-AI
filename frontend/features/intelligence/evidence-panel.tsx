"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { errorMessage } from "@/lib/error-message";
import { intelligenceApi } from "@/services/intelligence-api";
import type { EvidenceClaim, EvidenceResponse } from "@/types/intelligence";

const ELEMENT_LABELS: Record<string, string> = {
  scope: "Scope",
  metric: "Measurable result",
  timeframe: "Timeframe",
  outcome: "Outcome",
};

function labelFor(element: string): string {
  return ELEMENT_LABELS[element] ?? element;
}

/**
 * Checks each experience, project and achievement bullet for the elements that make a claim
 * convincing. Missing elements are named as text, not only as colour.
 */
export function EvidencePanel({ resumeId }: { resumeId: string }) {
  const [data, setData] = useState<EvidenceResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [onlyFlagged, setOnlyFlagged] = useState(false);

  useEffect(() => {
    let active = true;
    intelligenceApi
      .evidence(resumeId)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load the evidence check."));
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Evidence checker</CardTitle>
        <CardDescription>
          Each claim is checked against fixed rules. A missing element is a prompt to add detail
          from your own experience. Nothing is invented for you.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        {error ? <ErrorState description={error} /> : null}
        {!error && !data ? <Skeleton className="h-48 w-full" /> : null}
        {data ? (
          <EvidenceBody data={data} onlyFlagged={onlyFlagged} setOnlyFlagged={setOnlyFlagged} />
        ) : null}
      </CardContent>
    </Card>
  );
}

function EvidenceBody({
  data,
  onlyFlagged,
  setOnlyFlagged,
}: {
  data: EvidenceResponse;
  onlyFlagged: boolean;
  setOnlyFlagged: (value: boolean) => void;
}) {
  if (data.claims.length === 0) {
    return (
      <EmptyState
        title="No claims to check"
        description="Add experience, project or achievement bullets to your resume to see the evidence check."
      />
    );
  }

  const visible = onlyFlagged
    ? data.claims.filter((claim) => claim.elements_missing.length > 0)
    : data.claims;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Badge tone="primary">Checked {data.summary.checked}</Badge>
        <Badge tone="warning">Needs detail {data.summary.flagged}</Badge>
        <Badge tone="success">Complete {data.summary.complete}</Badge>
        <label className="ml-auto flex items-center gap-2">
          <input
            type="checkbox"
            checked={onlyFlagged}
            onChange={(event) => setOnlyFlagged(event.target.checked)}
          />
          Show only claims that need detail
        </label>
      </div>
      <ul className="flex flex-col gap-4">
        {visible.map((claim, index) => (
          <ClaimItem key={`${index}-${claim.text}`} claim={claim} />
        ))}
      </ul>
      <p className="text-muted-foreground text-xs">
        Method: {data.methodology.rules}. Evaluated by {data.methodology.evaluation}.
      </p>
    </div>
  );
}

function ClaimItem({ claim }: { claim: EvidenceClaim }) {
  return (
    <li className="border-border flex flex-col gap-3 rounded-lg border p-4">
      <p className="text-sm">{claim.text}</p>
      <p className="text-muted-foreground text-xs capitalize">Section: {claim.section}</p>
      <div className="flex flex-wrap gap-2">
        {claim.elements_present.map((element) => (
          <Badge key={`p-${element}`} tone="success">
            Has {labelFor(element).toLowerCase()}
          </Badge>
        ))}
        {claim.elements_missing.map((element) => (
          <Badge key={`m-${element}`} tone="warning">
            Missing {labelFor(element).toLowerCase()}
          </Badge>
        ))}
      </div>
      {claim.flags.length > 0 ? (
        <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
          {claim.flags.map((flag) => (
            <li key={flag.element}>
              {flag.suggestion}
              {flag.knowledge.length > 0 ? (
                <span className="text-xs"> ({flag.knowledge.length} reference(s) found)</span>
              ) : null}
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  );
}
