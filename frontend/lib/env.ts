import { z } from "zod";

/**
 * Public (browser-visible) environment variables.
 *
 * Next.js only inlines NEXT_PUBLIC_* values when they are referenced as literal
 * `process.env.NAME` expressions, so the raw object is built with literal keys.
 * Anything secret must never be prefixed with NEXT_PUBLIC_.
 */
const publicEnvSchema = z.object({
  NEXT_PUBLIC_APP_NAME: z.string().min(1).default("ResumeIntel AI"),
  NEXT_PUBLIC_API_BASE_URL: z.url({ message: "NEXT_PUBLIC_API_BASE_URL must be a valid URL" }),
  NEXT_PUBLIC_API_VERSION: z.literal("v1").default("v1"),
  NEXT_PUBLIC_SITE_URL: z
    .url({ message: "NEXT_PUBLIC_SITE_URL must be a valid URL" })
    .default("http://localhost:3000"),
});

export type PublicEnv = z.infer<typeof publicEnvSchema>;

export function parsePublicEnv(raw: Record<string, string | undefined>): PublicEnv {
  const result = publicEnvSchema.safeParse(raw);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `  - ${issue.path.join(".")}: ${issue.message}`)
      .join("\n");
    throw new Error(`Invalid frontend environment configuration:\n${details}`);
  }
  return result.data;
}

export const env: PublicEnv = parsePublicEnv({
  NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
  NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  NEXT_PUBLIC_API_VERSION: process.env.NEXT_PUBLIC_API_VERSION,
  NEXT_PUBLIC_SITE_URL: process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000",
});
