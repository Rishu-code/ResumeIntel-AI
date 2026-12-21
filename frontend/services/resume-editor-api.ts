import { apiRequest } from "@/services/api-client";
import type { EditableVersion } from "@/types/resume-editor";

export const resumeEditorApi = {
  /** Newest version first, so index 0 is the latest. */
  versions: (resumeId: string) =>
    apiRequest<EditableVersion[]>(
      `/resume-versions/?resume=${encodeURIComponent(resumeId)}&ordering=-version_number`,
    ),

  saveEdit: (resumeId: string, contentText: string) =>
    apiRequest<EditableVersion>("/resume-versions/", {
      method: "POST",
      body: { resume: resumeId, source: "manual_edit", content_text: contentText },
    }),
};
