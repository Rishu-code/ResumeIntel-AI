import { Badge } from "@/components/ui/feedback-primitives";
import { SkillRadar } from "@/features/career/skill-radar";
import type {
  LearningItem,
  LearningPlanResponse,
  PlanWeek,
  ProjectRecommendation,
} from "@/types/learning-plan";

const KIND_LABEL: Record<LearningItem["kind"], string> = {
  required: "Required",
  preferred: "Preferred",
  prerequisite: "Prerequisite",
};

const LEVEL_LABEL: Record<string, string> = {
  student: "Student",
  junior: "Junior",
  mid: "Mid-level",
  senior: "Senior",
};

const STYLE_LABEL: Record<string, string> = {
  reading: "Reading",
  video: "Video",
  hands_on: "Hands-on",
  project: "Project-led",
};

/** The result of a plan: analysis, radar, dependencies, weekly plan and projects. */
export function LearningPlanResult({ data }: { data: LearningPlanResponse }) {
  return (
    <div className="flex flex-col gap-8">
      <div className="border-border bg-muted/40 rounded-lg border p-4 text-sm">
        <p>{data.plan.estimate_note}</p>
        <p className="text-muted-foreground mt-2">{data.disclaimer}</p>
        <p className="text-muted-foreground mt-2">
          {data.plan.duration_days} days · {LEVEL_LABEL[data.config.experience_level]} ·{" "}
          {data.config.study_hours_per_week} study hours a week ·{" "}
          {STYLE_LABEL[data.config.learning_style]}
          {data.target_role ? ` · Target: ${data.target_role}` : ""}
        </p>
      </div>

      <section aria-labelledby="plan-analysis" className="flex flex-col gap-4">
        <h3 id="plan-analysis" className="text-base font-semibold">
          Skill analysis
        </h3>
        <AnalysisLists analysis={data.analysis} />
      </section>

      <section aria-labelledby="plan-radar" className="flex flex-col gap-3">
        <h3 id="plan-radar" className="text-base font-semibold">
          Skill radar
        </h3>
        <SkillRadar points={data.radar} />
      </section>

      <section aria-labelledby="plan-graph" className="flex flex-col gap-3">
        <h3 id="plan-graph" className="text-base font-semibold">
          Skill dependencies
        </h3>
        {data.dependency_graph.edges.length === 0 ? (
          <p className="text-muted-foreground text-sm">No prerequisite links for these skills.</p>
        ) : (
          <ul className="flex flex-col gap-1 text-sm">
            {data.dependency_graph.edges.map((edge) => (
              <li key={`${edge.from}-${edge.to}`}>
                {edge.from} <span aria-hidden="true">→</span> {edge.to}
                <span className="sr-only">
                  {" "}
                  (learn {edge.from} before {edge.to})
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="plan-weeks" className="flex flex-col gap-3">
        <h3 id="plan-weeks" className="text-base font-semibold">
          Weekly plan
        </h3>
        {data.plan.weeks.map((week) => (
          <WeekCard key={week.week} week={week} />
        ))}
        {data.plan.beyond_plan.length > 0 ? (
          <div className="text-sm">
            <p className="font-semibold">Not fitted into this plan</p>
            <p className="text-muted-foreground">
              These need more weeks or more study hours. Estimates only.
            </p>
            <ul className="mt-1 list-disc pl-5">
              {data.plan.beyond_plan.map((item) => (
                <li key={item.skill}>
                  {item.skill} (about {item.estimated_hours_left} h left)
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>

      <section aria-labelledby="plan-projects" className="flex flex-col gap-3">
        <h3 id="plan-projects" className="text-base font-semibold">
          Portfolio projects
        </h3>
        {data.projects.length === 0 ? (
          <p className="text-muted-foreground text-sm">No project matches the missing skills.</p>
        ) : (
          data.projects.map((project) => <ProjectCard key={project.id} project={project} />)
        )}
      </section>
    </div>
  );
}

function AnalysisLists({ analysis }: { analysis: LearningPlanResponse["analysis"] }) {
  const groups: Array<[string, string[]]> = [
    ["Existing skills", analysis.existing_skills],
    ["Missing mandatory skills", analysis.missing_mandatory_skills],
    ["Missing preferred skills", analysis.missing_preferred_skills],
    ["Transferable skills", analysis.transferable_skills],
    ["Skills requiring improvement", analysis.skills_requiring_improvement],
    ["Supporting skills", analysis.supporting_skills],
  ];
  return (
    <dl className="grid gap-4 sm:grid-cols-2">
      {groups.map(([label, skills]) => (
        <div key={label}>
          <dt className="font-medium">{label}</dt>
          <dd className="text-muted-foreground mt-1 text-sm">
            {skills.length === 0 ? "None" : skills.join(", ")}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function WeekCard({ week }: { week: PlanWeek }) {
  return (
    <details className="border-border rounded-lg border p-4" open={week.week === 1}>
      <summary className="cursor-pointer text-sm font-semibold">
        Week {week.week} · about {week.estimated_hours} h (estimate) · {week.objective}
      </summary>
      <div className="mt-4 flex flex-col gap-5 text-sm">
        {week.learning_items.length === 0 ? (
          <p className="text-muted-foreground">No new items this week.</p>
        ) : (
          week.learning_items.map((item) => <ItemBlock key={item.skill} item={item} />)
        )}
        {week.milestones.length > 0 ? (
          <div>
            <p className="font-semibold">Milestones</p>
            <ul className="mt-1 list-disc pl-5">
              {week.milestones.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          </div>
        ) : null}
        {week.portfolio_projects.length > 0 ? (
          <p>
            <span className="font-semibold">Project unlocked:</span>{" "}
            {week.portfolio_projects.map((p) => p.title).join(", ")}
          </p>
        ) : null}
      </div>
    </details>
  );
}

function ItemBlock({ item }: { item: LearningItem }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-semibold">{item.skill}</p>
        <Badge>{KIND_LABEL[item.kind]}</Badge>
        <span className="text-muted-foreground">about {item.estimated_hours} h (estimate)</span>
      </div>
      {item.prerequisites.length > 0 ? (
        <p>
          Prerequisites:{" "}
          {item.prerequisites
            .map(
              (p) => `${p.skill} (${p.status === "already_have" ? "you have it" : "learn first"})`,
            )
            .join(", ")}
        </p>
      ) : null}
      <div>
        <p className="font-medium">Learning resources</p>
        {item.learning_resources.length > 0 ? (
          <ul className="list-disc pl-5">
            {item.learning_resources.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        ) : (
          <p className="text-muted-foreground">{item.resources_note}</p>
        )}
      </div>
      <div>
        <p className="font-medium">Practical exercises</p>
        <ul className="list-disc pl-5">
          {item.exercises.map((e) => (
            <li key={e}>{e}</li>
          ))}
        </ul>
      </div>
      <p>
        <span className="font-medium">Assessment:</span> {item.assessment}
      </p>
      <p>
        <span className="font-medium">Interview preparation:</span> {item.interview_prep}
      </p>
    </div>
  );
}

function ProjectCard({ project }: { project: ProjectRecommendation }) {
  return (
    <article className="border-border rounded-lg border p-4 text-sm">
      <h4 className="font-semibold">{project.title}</h4>
      <p className="mt-1">{project.problem_statement}</p>
      <p className="mt-2">
        <span className="font-medium">Technology stack:</span> {project.technology_stack.join(", ")}
      </p>
      <p>
        <span className="font-medium">Required skills:</span> {project.required_skills.join(", ")}
      </p>
      <p>
        <span className="font-medium">Covers missing skills:</span>{" "}
        {project.covers_missing_skills.join(", ")}
      </p>
      <div className="mt-2">
        <p className="font-medium">Features</p>
        <ul className="list-disc pl-5">
          {project.features.map((f) => (
            <li key={f}>{f}</li>
          ))}
        </ul>
      </div>
      <div className="mt-2">
        <p className="font-medium">Development milestones</p>
        <ol className="list-decimal pl-5">
          {project.development_milestones.map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ol>
      </div>
      <div className="mt-2">
        <p className="font-medium">Expected learning outcomes</p>
        <ul className="list-disc pl-5">
          {project.expected_learning_outcomes.map((o) => (
            <li key={o}>{o}</li>
          ))}
        </ul>
      </div>
      <p className="text-muted-foreground mt-2">
        Estimated effort: {project.estimated_weeks} weeks (estimate)
      </p>
    </article>
  );
}
