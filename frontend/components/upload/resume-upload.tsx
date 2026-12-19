"use client";

import { FileText, Upload } from "lucide-react";
import { useId, useRef, useState, type DragEvent } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const RESUME_MAX_BYTES = 5 * 1024 * 1024;
export const RESUME_ACCEPT = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain",
];
const RESUME_EXTENSIONS = [".pdf", ".docx", ".txt"];

export type ResumeFileError = "type" | "size" | "empty";

const errorMessages: Record<ResumeFileError, string> = {
  type: "That file type is not supported. Upload a PDF, DOCX or TXT file.",
  size: "That file is larger than 5 MB. Choose a smaller file.",
  empty: "That file is empty. Choose a different file.",
};

/** Pure validation so it can be unit tested without a DOM. Returns null when the file is valid. */
export function validateResumeFile(file: {
  name: string;
  size: number;
  type: string;
}): ResumeFileError | null {
  const lower = file.name.toLowerCase();
  const typeOk =
    RESUME_ACCEPT.includes(file.type) || RESUME_EXTENSIONS.some((ext) => lower.endsWith(ext));
  if (!typeOk) return "type";
  if (file.size === 0) return "empty";
  if (file.size > RESUME_MAX_BYTES) return "size";
  return null;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

interface ResumeUploadProps {
  onFileAccepted: (file: File) => void;
  disabled?: boolean;
  className?: string;
  /** Helper text under the title. Pages that store the file should say so here. */
  hint?: string;
}

/**
 * Drag-and-drop resume picker. The dropzone is also a real button, so keyboard and screen
 * reader users can open the file dialog without dragging. Validation errors are announced.
 */
export function ResumeUpload({
  onFileAccepted,
  disabled = false,
  className,
  hint = "PDF, DOCX or TXT, up to 5 MB. Your file is not stored by this demo.",
}: ResumeUploadProps) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [selected, setSelected] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  function handleFile(file: File | undefined) {
    if (!file) return;
    const problem = validateResumeFile(file);
    if (problem) {
      setSelected(null);
      setError(errorMessages[problem]);
      return;
    }
    setError(null);
    setSelected(file);
    onFileAccepted(file);
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    if (disabled) return;
    handleFile(event.dataTransfer.files[0]);
  }

  return (
    <div className={cn("flex flex-col gap-3", className)}>
      <div
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={cn(
          "flex flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed p-8 text-center transition-colors",
          dragging ? "border-primary bg-primary/5" : "border-border bg-card",
          disabled && "opacity-60",
        )}
      >
        <div className="bg-primary/10 text-primary flex size-12 items-center justify-center rounded-full">
          {selected ? <FileText aria-hidden="true" /> : <Upload aria-hidden="true" />}
        </div>
        <div>
          <p className="font-semibold">Drag and drop your resume here</p>
          <p className="text-muted-foreground mt-1 text-sm">{hint}</p>
        </div>
        <Button
          variant="outline"
          size="sm"
          disabled={disabled}
          onClick={() => inputRef.current?.click()}
        >
          Choose file
        </Button>
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          accept={[...RESUME_ACCEPT, ...RESUME_EXTENSIONS].join(",")}
          className="sr-only"
          tabIndex={-1}
          aria-label="Resume file"
          disabled={disabled}
          onChange={(event) => {
            handleFile(event.target.files?.[0]);
            event.target.value = "";
          }}
        />
      </div>
      {selected ? (
        <p className="text-muted-foreground text-sm">
          Selected: <span className="text-foreground font-medium">{selected.name}</span> (
          {formatBytes(selected.size)})
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="text-error-text text-sm font-medium">
          {error}
        </p>
      ) : null}
    </div>
  );
}
