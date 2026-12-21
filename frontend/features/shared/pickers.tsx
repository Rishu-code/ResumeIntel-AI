"use client";

import { useEffect, useState } from "react";

import { Field, Select } from "@/components/ui/form";
import { jobsApi } from "@/services/jobs-api";
import { resumesApi } from "@/services/resumes-api";
import type { JobDescription } from "@/types/jobs";
import type { ResumeSummary, VersionSummary } from "@/types/resumes";

/** Job dropdown. An empty value means no job is linked. */
export function JobPicker({
  id,
  label,
  value,
  onChange,
  optional = true,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (jobId: string) => void;
  optional?: boolean;
}) {
  const [jobs, setJobs] = useState<JobDescription[]>([]);

  useEffect(() => {
    let active = true;
    jobsApi
      .list()
      .then((list) => {
        if (active) setJobs(list);
      })
      .catch(() => {
        if (active) setJobs([]);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <Field id={id} label={label}>
      {(props) => (
        <Select {...props} value={value} onChange={(event) => onChange(event.target.value)}>
          <option value="">{optional ? "No job linked" : "Choose a job"}</option>
          {jobs.map((job) => (
            <option key={job.id} value={job.id}>
              {job.title}
              {job.company ? ` at ${job.company}` : ""}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );
}

/**
 * Two dropdowns: a resume, then one of its versions. The version id is what the optimizer,
 * career goals and cover letters need. An empty value means nothing is chosen yet.
 */
export function VersionPicker({
  id,
  label,
  value,
  onChange,
  resumeId,
  onResumeChange,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (versionId: string) => void;
  resumeId: string;
  onResumeChange: (resumeId: string) => void;
}) {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  // Versions are stored with the resume they belong to, so a stale list is never shown.
  const [loaded, setLoaded] = useState<{ resumeId: string; list: VersionSummary[] }>({
    resumeId: "",
    list: [],
  });
  const versions = resumeId && loaded.resumeId === resumeId ? loaded.list : [];

  useEffect(() => {
    let active = true;
    resumesApi
      .list()
      .then((list) => {
        if (active) setResumes(list);
      })
      .catch(() => {
        if (active) setResumes([]);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!resumeId) return;
    let active = true;
    resumesApi
      .versions(resumeId)
      .then((list) => {
        if (active) setLoaded({ resumeId, list });
      })
      .catch(() => {
        if (active) setLoaded({ resumeId, list: [] });
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <Field id={`${id}-resume`} label="Resume">
        {(props) => (
          <Select
            {...props}
            value={resumeId}
            onChange={(event) => {
              onResumeChange(event.target.value);
              onChange("");
            }}
          >
            <option value="">Choose a resume</option>
            {resumes.map((resume) => (
              <option key={resume.id} value={resume.id}>
                {resume.title}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Field id={id} label={label}>
        {(props) => (
          <Select
            {...props}
            value={value}
            disabled={!resumeId}
            onChange={(event) => onChange(event.target.value)}
          >
            <option value="">{resumeId ? "Choose a version" : "Choose a resume first"}</option>
            {versions.map((version) => (
              <option key={version.id} value={version.id}>
                Version {version.version_number}
              </option>
            ))}
          </Select>
        )}
      </Field>
    </div>
  );
}
