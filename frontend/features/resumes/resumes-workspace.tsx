"use client";

import { useState } from "react";

import { ResumeList } from "@/features/resumes/resume-list";
import { ResumeUploadPanel } from "@/features/resumes/upload-panel";

/** Upload and list together. When a parse ends, the list reloads so it shows the new status. */
export function ResumesWorkspace() {
  const [refreshKey, setRefreshKey] = useState(0);
  return (
    <div className="grid gap-6">
      <ResumeUploadPanel onFinished={() => setRefreshKey((key) => key + 1)} />
      <section aria-label="Resume list" className="grid gap-3">
        <h2 className="text-lg font-semibold">Your resumes</h2>
        <ResumeList refreshKey={refreshKey} />
      </section>
    </div>
  );
}
