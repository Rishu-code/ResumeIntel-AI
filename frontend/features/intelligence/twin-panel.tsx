"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { errorMessage } from "@/lib/error-message";
import { intelligenceApi } from "@/services/intelligence-api";
import type { TwinResponse } from "@/types/intelligence";

/** Structured read of the latest resume version: roles, skills, education and certifications. */
export function TwinPanel({ resumeId }: { resumeId: string }) {
  const [data, setData] = useState<TwinResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    intelligenceApi
      .twin(resumeId)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load the digital twin."));
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Digital twin</CardTitle>
        <CardDescription>
          A structured read of your latest version, built by fixed rules. Line numbers point back to
          the resume text.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        {error ? <ErrorState description={error} /> : null}
        {!error && !data ? <Skeleton className="h-48 w-full" /> : null}
        {data ? <TwinBody data={data} /> : null}
      </CardContent>
    </Card>
  );
}

function TwinBody({ data }: { data: TwinResponse }) {
  const { twin } = data;
  return (
    <div className="flex flex-col gap-6">
      <p className="text-muted-foreground text-sm">
        Estimated score <strong className="text-foreground">{data.score.overall}</strong> out of
        100, coverage {data.score.confidence}%. {data.disclaimer}
      </p>

      <section aria-labelledby="twin-roles" className="flex flex-col gap-3">
        <h3 id="twin-roles" className="text-base font-semibold">
          Experience
        </h3>
        {twin.roles.length === 0 ? (
          <p className="text-muted-foreground text-sm">No experience section was found.</p>
        ) : (
          twin.roles.map((role, index) => (
            <div key={`${role.heading?.text ?? "role"}-${index}`} className="flex flex-col gap-2">
              <p className="text-sm font-medium">
                {role.heading?.text ?? "Untitled role"}
                {role.heading?.line ? (
                  <span className="text-muted-foreground"> (line {role.heading.line})</span>
                ) : null}
              </p>
              <ul className="text-muted-foreground ml-5 list-disc space-y-1 text-sm">
                {role.bullets.map((bullet) => (
                  <li key={`${bullet.line ?? "x"}-${bullet.text}`}>
                    {bullet.text}
                    {bullet.line ? <span className="sr-only"> (line {bullet.line})</span> : null}
                  </li>
                ))}
              </ul>
            </div>
          ))
        )}
      </section>

      <section aria-labelledby="twin-skills" className="flex flex-col gap-3">
        <h3 id="twin-skills" className="text-base font-semibold">
          Skills
        </h3>
        {twin.skills.length === 0 ? (
          <p className="text-muted-foreground text-sm">No skills section was found.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {twin.skills.map((skill) => (
              <Badge key={skill.name} tone="primary">
                {skill.name}
              </Badge>
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        <section aria-labelledby="twin-education" className="flex flex-col gap-2">
          <h3 id="twin-education" className="text-base font-semibold">
            Education
          </h3>
          {twin.education.length === 0 ? (
            <p className="text-muted-foreground text-sm">None found.</p>
          ) : (
            <ul className="text-muted-foreground space-y-1 text-sm">
              {twin.education.map((item) => (
                <li key={`${item.line ?? "x"}-${item.text}`}>{item.text}</li>
              ))}
            </ul>
          )}
        </section>
        <section aria-labelledby="twin-certs" className="flex flex-col gap-2">
          <h3 id="twin-certs" className="text-base font-semibold">
            Certifications
          </h3>
          {twin.certifications.length === 0 ? (
            <p className="text-muted-foreground text-sm">None found.</p>
          ) : (
            <ul className="text-muted-foreground space-y-1 text-sm">
              {twin.certifications.map((item) => (
                <li key={`${item.line ?? "x"}-${item.text}`}>{item.text}</li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
