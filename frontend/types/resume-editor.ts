/** Text-only resume editor (Phase 12). Mirrors ResumeVersionSerializer for the fields used here. */

export interface EditableVersion {
  id: string;
  version_number: number;
  source: string;
  content_text: string;
  created_at: string;
}
