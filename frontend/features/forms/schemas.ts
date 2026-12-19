import { z } from "zod";

export const contactSchema = z.object({
  name: z.string().trim().min(2, "Enter your name (at least 2 characters)."),
  email: z.email("Enter a valid email address."),
  topic: z.enum(["general", "bug", "privacy", "partnership"], { message: "Choose a topic." }),
  message: z
    .string()
    .trim()
    .min(10, "Write at least 10 characters so we can help.")
    .max(2000, "Keep the message under 2000 characters."),
});

export type ContactInput = z.infer<typeof contactSchema>;

/** Must match the backend rule (PASSWORD_MIN_LENGTH in apps/accounts/serializers.py). */
export const PASSWORD_MIN_LENGTH = 10;

export const loginSchema = z.object({
  email: z.email("Enter a valid email address."),
  // Login only checks that something was typed; the server decides whether it is correct.
  password: z.string().min(1, "Enter your password."),
});

export type LoginInput = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    name: z.string().trim().min(2, "Enter your name (at least 2 characters)."),
    email: z.email("Enter a valid email address."),
    password: z
      .string()
      .min(PASSWORD_MIN_LENGTH, `Use at least ${PASSWORD_MIN_LENGTH} characters.`),
    confirm: z.string(),
    terms: z.literal(true, { message: "You must accept the terms to continue." }),
  })
  .refine((data) => data.password === data.confirm, {
    path: ["confirm"],
    message: "Passwords do not match.",
  });

export type RegisterInput = z.infer<typeof registerSchema>;

export const emailOnlySchema = z.object({
  email: z.email("Enter a valid email address."),
});

export type EmailOnlyInput = z.infer<typeof emailOnlySchema>;

export const newPasswordSchema = z
  .object({
    password: z
      .string()
      .min(PASSWORD_MIN_LENGTH, `Use at least ${PASSWORD_MIN_LENGTH} characters.`),
    confirm: z.string(),
  })
  .refine((data) => data.password === data.confirm, {
    path: ["confirm"],
    message: "Passwords do not match.",
  });

export type NewPasswordInput = z.infer<typeof newPasswordSchema>;

export const passwordChangeSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: z
      .string()
      .min(PASSWORD_MIN_LENGTH, `Use at least ${PASSWORD_MIN_LENGTH} characters.`),
    confirm: z.string(),
  })
  .refine((data) => data.new_password === data.confirm, {
    path: ["confirm"],
    message: "Passwords do not match.",
  });

export type PasswordChangeInput = z.infer<typeof passwordChangeSchema>;
