"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { portfolioApi } from "@/services/portfolio-api";
import {
  PORTFOLIO_CATEGORY_LABEL,
  PORTFOLIO_FAILURE_MESSAGE,
  type CheckStatus,
  type PortfolioAnalysis,
  type PortfolioCheck,
} from "@/types/portfolio";

const STATUS_TONE: Record<CheckStatus, "success" | "warning" | "error" | "neutral"> = {
  pass: "success",
  warn: "warning",
  fail: "error",
  info: "neutral",
};
const STATUS_LABEL: Record<CheckStatus, string> = {
  pass: "Pass",
  warn: "Check",
  fail: "Fix",
  info: "Note",
};
const PRIORITY_TONE = { high: "error", medium: "warning", low: "neutral" } as const;

/** Portfolio website checks. Static, rule-based, and no score. */
export function PortfolioAnalyzer() {
  const [history, setHistory] = useState<PortfolioAnalysis[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    portfolioApi
      .list()
      .then((rows) => {
        if (active) setHistory(rows);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load your earlier checks."));
      });
    return () => {
      active = false;
    };
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const analysis = await portfolioApi.create(url.trim());
      setHistory((current) => [analysis, ...(current ?? [])]);
      setSelectedId(analysis.id);
    } catch (err: unknown) {
      setError(errorMessage(err, "The portfolio could not be checked."));
    } finally {
      setBusy(false);
    }
  }

  if (error && history === null) return <ErrorState description={error} />;
  if (history === null) return <Skeleton className="h-64 w-full" />;

  const selected = history.find((row) => row.id === selectedId) ?? history[0] ?? null;

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>Check a portfolio page</CardTitle>
          <CardDescription>
            Enter the public address of your portfolio. The check reads the page and its same-site
            links once. It does not log in, submit forms or read private pages.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
            <Field id="portfolio-url" label="Portfolio address">
              {(props) => (
                <Input
                  {...props}
                  type="url"
                  inputMode="url"
                  placeholder="https://your-name.example"
                  value={url}
                  maxLength={500}
                  onChange={(event) => setUrl(event.target.value)}
                />
              )}
            </Field>
            <p className="text-muted-foreground text-xs">
              Public http or https pages on the standard ports only. Private and local addresses are
              refused. robots.txt is respected, and scripts and images are not fetched.
            </p>
            {error ? <ErrorState description={error} /> : null}
            <div>
              <Button type="submit" loading={busy} disabled={!url.trim()}>
                Check portfolio
              </Button>
            </div>
            {busy ? (
              <p role="status" className="text-muted-foreground text-sm">
                Checking the page. This can take up to 30 seconds.
              </p>
            ) : null}
          </form>
        </CardContent>
      </Card>

      {history.length === 0 ? (
        <EmptyState
          title="No checks yet"
          description="Enter your portfolio address above to get a first set of recommendations."
        />
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Your checks</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-6">
              <Field id="portfolio-select" label="Choose a check">
                {(props) => (
                  <select
                    {...props}
                    className="border-input bg-background rounded-md border px-3 py-2 text-sm"
                    value={selected?.id ?? ""}
                    onChange={(event) => setSelectedId(event.target.value)}
                  >
                    {history.map((row) => (
                      <option key={row.id} value={row.id}>
                        {row.url} ({row.status})
                      </option>
                    ))}
                  </select>
                )}
              </Field>
              {selected ? <PortfolioResult analysis={selected} /> : null}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

export function PortfolioResult({ analysis }: { analysis: PortfolioAnalysis }) {
  if (analysis.status === "failed") {
    const message =
      PORTFOLIO_FAILURE_MESSAGE[analysis.failure_reason] ?? "The portfolio could not be checked.";
    return (
      <section aria-labelledby="portfolio-failed" className="flex flex-col gap-2">
        <h3 id="portfolio-failed" className="text-base font-semibold">
          This page was not checked
        </h3>
        <p role="alert" className="text-sm">
          {message}
        </p>
      </section>
    );
  }

  const summary = analysis.report.summary ?? { pass: 0, warn: 0, fail: 0, info: 0 };
  const groups = groupByCategory(analysis.findings);
  const recommendations = analysis.report.recommendations ?? [];
  const broken = analysis.report.broken_links ?? [];

  return (
    <div className="flex flex-col gap-8">
      <section aria-labelledby="portfolio-summary" className="flex flex-col gap-3">
        <h3 id="portfolio-summary" className="text-base font-semibold">
          Summary for {analysis.final_url || analysis.url}
        </h3>
        <div className="flex flex-wrap gap-2 text-sm">
          <Badge tone="success">{summary.pass} passed</Badge>
          <Badge tone="warning">{summary.warn} to check</Badge>
          <Badge tone="error">{summary.fail} to fix</Badge>
          <Badge tone="neutral">{summary.info} notes</Badge>
        </div>
        <p className="text-muted-foreground text-sm">
          These are checks of the page, not a score. Each result says what the analyzer could see.
        </p>
        {analysis.report.limits ? (
          <p className="text-muted-foreground text-xs">{analysis.report.limits}</p>
        ) : null}
      </section>

      <section aria-labelledby="portfolio-recs" className="flex flex-col gap-3">
        <h3 id="portfolio-recs" className="text-base font-semibold">
          What to do next
        </h3>
        {recommendations.length === 0 ? (
          <p className="text-sm">Nothing to change in these checks.</p>
        ) : (
          <ol className="flex list-none flex-col gap-3">
            {recommendations.map((item, index) => (
              <li
                key={`${item.check}-${index}`}
                className="flex flex-col gap-1 rounded-md border p-3"
              >
                <div className="flex items-center gap-2">
                  <Badge tone={PRIORITY_TONE[item.priority]}>{item.priority} priority</Badge>
                </div>
                <p className="text-sm">{item.action}</p>
              </li>
            ))}
          </ol>
        )}
      </section>

      {Object.entries(groups).map(([category, items]) => (
        <section key={category} aria-labelledby={`cat-${category}`} className="flex flex-col gap-3">
          <h3 id={`cat-${category}`} className="text-base font-semibold">
            {PORTFOLIO_CATEGORY_LABEL[category] ?? category}
          </h3>
          <ul className="flex flex-col gap-2">
            {items.map((item) => (
              <li key={item.id} className="flex flex-col gap-1 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={STATUS_TONE[item.status]}>{STATUS_LABEL[item.status]}</Badge>
                  <span className="font-medium">{item.title}</span>
                </div>
                <span className="text-muted-foreground">{item.detail}</span>
              </li>
            ))}
          </ul>
        </section>
      ))}

      {broken.length > 0 ? (
        <section aria-labelledby="portfolio-broken" className="flex flex-col gap-2">
          <h3 id="portfolio-broken" className="text-base font-semibold">
            Links that did not load
          </h3>
          <ul className="list-disc pl-5 text-sm">
            {broken.map((link) => (
              <li key={link} className="break-all">
                {link}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

function groupByCategory(items: PortfolioCheck[]): Record<string, PortfolioCheck[]> {
  return items.reduce<Record<string, PortfolioCheck[]>>((groups, item) => {
    groups[item.category] = [...(groups[item.category] ?? []), item];
    return groups;
  }, {});
}
