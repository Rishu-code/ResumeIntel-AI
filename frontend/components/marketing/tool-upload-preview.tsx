"use client";

import { useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ResumeUpload } from "@/components/upload/resume-upload";
import { showToast } from "@/stores/toast-store";

/**
 * Upload preview for tool pages whose analysis is not built yet. It validates the file and
 * reports what it received. It does not analyse, store or score anything.
 */
export function ToolUploadPreview({ toolName }: { toolName: string }) {
  const [fileName, setFileName] = useState<string | null>(null);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Try the upload</CardTitle>
        <CardDescription>
          This checks the file type and size only. Nothing is uploaded or analysed yet.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ResumeUpload
          onFileAccepted={(file) => {
            setFileName(file.name);
            showToast(
              `${file.name} passed the file checks. ${toolName} is not available yet.`,
              "info",
            );
          }}
        />
        {fileName ? (
          <p role="status" className="text-muted-foreground mt-4 text-sm">
            File checks passed for {fileName}. Analysis will appear here when {toolName} is
            available.
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
