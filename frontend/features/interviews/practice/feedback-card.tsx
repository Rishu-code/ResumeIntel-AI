import { Badge } from "@/components/ui/feedback-primitives";
import { DIMENSION_LABEL, type PracticeFeedback } from "@/types/interview-practice";

/** Feedback for one answer. Every line is a fixed-rule estimate of the text, not a judgement. */
export function FeedbackCard({
  question,
  feedback,
  followUpAdded,
}: {
  question: string;
  feedback: PracticeFeedback;
  followUpAdded: boolean;
}) {
  const dimensions = feedback.breakdown.dimensions ?? {};
  const concept = feedback.breakdown.concept_check ?? null;
  const outline = feedback.breakdown.outline ?? [];

  return (
    <section aria-labelledby="feedback-heading" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <h3 id="feedback-heading" className="text-base font-semibold">
          Feedback on your answer
        </h3>
        <Badge tone="primary">Score {feedback.score}/10 (practice estimate)</Badge>
        {feedback.breakdown.timed_out ? <Badge tone="warning">Over the time limit</Badge> : null}
      </div>
      <p className="text-muted-foreground text-sm">{question}</p>

      <dl className="grid gap-2 sm:grid-cols-2">
        {Object.entries(dimensions).map(([name, value]) => (
          <div key={name} className="flex items-center justify-between gap-3 text-sm">
            <dt>{DIMENSION_LABEL[name] ?? name}</dt>
            <dd className="font-medium">
              {value === null ? "Not measured" : `${Math.round((value ?? 0) * 100)}%`}
            </dd>
          </div>
        ))}
      </dl>

      {feedback.strengths.length > 0 ? (
        <div>
          <h4 className="text-sm font-semibold">What worked</h4>
          <ul className="list-disc pl-5 text-sm">
            {feedback.strengths.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {feedback.improvements.length > 0 ? (
        <div>
          <h4 className="text-sm font-semibold">What to improve</h4>
          <ul className="list-disc pl-5 text-sm">
            {feedback.improvements.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {concept ? (
        <div className="bg-muted/40 rounded-lg p-3 text-sm">
          <h4 className="font-semibold">Technical coverage for {concept.skill}</h4>
          <p>
            Named in your answer: {concept.mentioned.length ? concept.mentioned.join(", ") : "none"}
            .
          </p>
          {concept.not_mentioned.length ? (
            <p>Expected but not named: {concept.not_mentioned.join(", ")}.</p>
          ) : null}
          <p className="text-muted-foreground mt-1 text-xs">{concept.note}</p>
        </div>
      ) : null}

      {followUpAdded ? (
        <p role="status" className="text-sm font-medium">
          A follow-up question has been added after this one.
        </p>
      ) : null}

      {outline.length > 0 ? (
        <div>
          <h4 className="text-sm font-semibold">An improved answer outline</h4>
          <p className="text-muted-foreground text-xs">
            Fill in the brackets with facts you can verify. The outline adds no facts of its own.
          </p>
          <ol className="mt-2 list-decimal pl-5 text-sm">
            {outline.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      ) : null}
    </section>
  );
}
