"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { knowledgeApi } from "@/services/knowledge-api";
import type { KnowledgeHit, KnowledgeSource } from "@/types/knowledge";

/** Approved sources and a keyword search over them. Every hit names its source and licence. */
export function KnowledgeWorkspace() {
  const [sources, setSources] = useState<KnowledgeSource[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    knowledgeApi
      .sources()
      .then((list) => {
        if (active) setSources(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load the knowledge base."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <ErrorState description={error} />;
  if (!sources) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>Search the knowledge base</CardTitle>
          <CardDescription>
            Only approved sources are searched. Each result shows the source it came from and the
            licence it was published under.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <SearchForm />
        </CardContent>
      </Card>

      {sources.length === 0 ? (
        <EmptyState
          title="No approved sources yet"
          description="Sources are added and approved by staff after their licence is checked."
        />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Approved sources</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-4">
              {sources.map((source) => (
                <li key={source.slug} className="border-border rounded-lg border p-4">
                  <p className="font-semibold">{source.title}</p>
                  <p className="text-muted-foreground mt-1 text-sm">
                    {source.publisher ? `${source.publisher} · ` : ""}Licence: {source.licence}
                  </p>
                  <p className="text-muted-foreground mt-1 font-mono text-xs">{source.slug}</p>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function SearchForm() {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<KnowledgeHit[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setError("Type a word or phrase to search for.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setHits(await knowledgeApi.search(trimmed));
    } catch (err) {
      setError(errorMessage(err, "The search did not work. Try again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <form onSubmit={onSubmit} className="flex flex-col gap-4 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Field id="knowledge-query" label="Search for">
            {(props) => (
              <Input
                {...props}
                value={query}
                maxLength={300}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="for example: measurable result"
              />
            )}
          </Field>
        </div>
        <Button type="submit" loading={busy}>
          Search
        </Button>
      </form>

      {error ? (
        <p role="alert" className="text-error-text text-sm">
          {error}
        </p>
      ) : null}

      {hits === null ? null : hits.length === 0 ? (
        <p className="text-muted-foreground text-sm">No approved source matches that search.</p>
      ) : (
        <ul className="flex flex-col gap-4">
          {hits.map((hit) => (
            <li key={hit.chunk_id} className="border-border rounded-lg border p-4">
              <p className="text-sm">{hit.text}</p>
              <p className="text-muted-foreground mt-2 text-xs">
                Source: <span className="font-mono">{hit.source_id}</span> · Licence: {hit.licence}
                {hit.url ? (
                  <>
                    {" · "}
                    <a href={hit.url} className="underline" rel="noopener noreferrer nofollow">
                      Link
                    </a>
                  </>
                ) : null}
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
