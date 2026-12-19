/** Resume upload, parsing and preview types. They mirror backend/apps/resumes (schemas.py, serializers.py). */

export type ParseStatus = "queued" | "running" | "succeeded" | "failed";

export interface ParseJob {
  id: string;
  resume: string;
  version: string | null;
  status: ParseStatus;
  progress: number;
  error_code: string;
  error_message: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface SourceFile {
  id: string;
  original_name: string;
  extension: "pdf" | "docx" | "txt";
  declared_content_type: string;
  size_bytes: number;
  sha256: string;
  available: boolean;
  created_at: string;
}

export interface ResumeSummary {
  id: string;
  title: string;
  language: string;
  latest_version: string | null;
  source_file: SourceFile | null;
  latest_parse_job: ParseJob | null;
  created_at: string;
  updated_at: string;
}

export interface UploadResult {
  resume: ResumeSummary;
  job: ParseJob;
}

export interface Evidence {
  page: number | null;
  bbox: [number, number, number, number] | null;
  snippet: string;
}

export interface Extracted<T> {
  value: T | null;
  confidence: number;
  evidence: Evidence[];
}

export interface ExperienceItem {
  title: string | null;
  company: string | null;
  start: string | null;
  end: string | null;
  highlights: string[];
}

export interface EducationItem {
  institution: string | null;
  degree: string | null;
  start: string | null;
  end: string | null;
  details: string[];
}

export interface ProjectItem {
  name: string | null;
  description: string | null;
  url: string | null;
  highlights: string[];
}

export interface ParsedContact {
  name: Extracted<string>;
  email: Extracted<string>;
  phone: Extracted<string>;
  location: Extracted<string>;
  github_url: Extracted<string>;
  linkedin_url: Extracted<string>;
  portfolio_url: Extracted<string>;
}

export interface ParsedResume {
  contact: ParsedContact;
  professional_summary: Extracted<string>;
  career_objective: Extracted<string>;
  technical_skills: Extracted<string[]>;
  soft_skills: Extracted<string[]>;
  experience: Extracted<ExperienceItem[]>;
  education: Extracted<EducationItem[]>;
  projects: Extracted<ProjectItem[]>;
  certifications: Extracted<string[]>;
  achievements: Extracted<string[]>;
  languages: Extracted<string[]>;
  sections_detected: string[];
  warnings: string[];
  parser: {
    format: "pdf" | "docx" | "txt";
    page_count: number | null;
    ocr_used: boolean;
    nlp_model: string | null;
  };
  overall_confidence: number;
}

export interface PreviewBlock {
  text: string;
  bbox: number[] | null;
  column: number | null;
}

export interface PreviewPage {
  number: number | null;
  width: number | null;
  height: number | null;
  blocks: PreviewBlock[];
}

export interface ResumePreview {
  resume: string;
  version: string;
  version_number: number;
  overall_confidence: number;
  parsed: ParsedResume;
  pages: PreviewPage[];
}

export interface VersionSummary {
  id: string;
  version_number: number;
  source: string;
  content_sha256: string;
  created_at: string;
  parse_confidence: number | null;
}
