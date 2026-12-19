"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Field, Input } from "@/components/ui/form";
import {
  emailOnlySchema,
  loginSchema,
  newPasswordSchema,
  PASSWORD_MIN_LENGTH,
  registerSchema,
  type EmailOnlyInput,
  type LoginInput,
  type NewPasswordInput,
  type RegisterInput,
} from "@/features/forms/schemas";
import { authErrorMessage, fieldErrors } from "@/lib/auth-messages";
import { safeNextPath } from "@/lib/safe-next";
import { authApi, googleSignInUrl } from "@/services/auth-api";
import { ApiError } from "@/types/api";

const GOOGLE_FAILED_MESSAGE =
  "Google sign-in did not complete. Try again, or use your email and password.";

/** Plain link to the backend's Google sign-in. The API answers 503 until Google is configured. */
function GoogleButton({ label }: { label: string }) {
  return (
    <a
      href={googleSignInUrl()}
      className="border-border bg-card hover:bg-muted focus-visible:ring-ring inline-flex h-10 w-full items-center justify-center gap-2 rounded-lg border text-sm font-semibold focus-visible:ring-2 focus-visible:outline-none"
    >
      {label}
    </a>
  );
}

function FormAlert({ message }: { message?: string }) {
  if (!message) return null;
  return (
    <p role="alert" className="text-error-text text-sm font-medium">
      {message}
    </p>
  );
}

export function LoginForm({
  nextPath,
  initialError,
}: {
  nextPath?: string;
  initialError?: string;
}) {
  const router = useRouter();
  const [banner, setBanner] = useState<string | undefined>(
    initialError === "google_sign_in_failed" ? GOOGLE_FAILED_MESSAGE : undefined,
  );
  const [unverifiedEmail, setUnverifiedEmail] = useState<string | null>(null);
  const [resent, setResent] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const onSubmit = handleSubmit(async (values) => {
    setBanner(undefined);
    setUnverifiedEmail(null);
    try {
      await authApi.login(values.email, values.password);
      router.replace(safeNextPath(nextPath));
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError && error.code === "email_not_verified") {
        setUnverifiedEmail(values.email);
      }
      setError("root", { message: authErrorMessage(error) });
    }
  });

  const resend = async () => {
    if (!unverifiedEmail) return;
    await authApi.resendVerification(unverifiedEmail).catch(() => undefined);
    setResent(true);
  };

  return (
    <Card>
      <form noValidate aria-label="Log in" onSubmit={onSubmit}>
        <CardContent className="grid gap-5 pt-6">
          <FormAlert message={errors.root?.message ?? banner} />
          <Field id="login-email" label="Email" error={errors.email?.message}>
            {(props) => (
              <Input type="email" autoComplete="email" {...props} {...register("email")} />
            )}
          </Field>
          <Field id="login-password" label="Password" error={errors.password?.message}>
            {(props) => (
              <Input
                type="password"
                autoComplete="current-password"
                {...props}
                {...register("password")}
              />
            )}
          </Field>
          {unverifiedEmail ? (
            <div className="text-sm">
              {resent ? (
                <p>If the account needs verification, a new link has been sent.</p>
              ) : (
                <Button type="button" variant="secondary" onClick={resend}>
                  Resend verification email
                </Button>
              )}
            </div>
          ) : null}
        </CardContent>
        <CardFooter className="flex-col items-stretch gap-3">
          <Button type="submit" loading={isSubmitting}>
            Log in
          </Button>
          <GoogleButton label="Continue with Google" />
          <p className="text-muted-foreground text-center text-sm">
            <Link href="/forgot-password" className="text-primary underline underline-offset-4">
              Forgot password?
            </Link>
          </p>
          <p className="text-muted-foreground text-center text-sm">
            No account yet?{" "}
            <Link
              href="/register"
              className="text-primary font-semibold underline underline-offset-4"
            >
              Create one
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}

export function RegisterForm() {
  const [submittedEmail, setSubmittedEmail] = useState<string | null>(null);
  const [resent, setResent] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterInput>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      name: "",
      email: "",
      password: "",
      confirm: "",
      terms: false as unknown as true,
    },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      await authApi.register({
        email: values.email,
        password: values.password,
        display_name: values.name,
      });
      setSubmittedEmail(values.email);
    } catch (error) {
      const fields = fieldErrors(error);
      if (fields.email) setError("email", { message: fields.email });
      if (fields.password) setError("password", { message: fields.password });
      if (!fields.email && !fields.password) {
        setError("root", { message: authErrorMessage(error) });
      }
    }
  });

  if (submittedEmail) {
    return (
      <Card>
        <CardContent className="grid gap-4 pt-6">
          <h2 className="text-lg font-semibold">Check your inbox</h2>
          <p className="text-sm">
            We sent a verification link to <strong>{submittedEmail}</strong>. It expires in 48
            hours. You can log in after you open it.
          </p>
          {resent ? (
            <p className="text-sm">If the account needs verification, a new link has been sent.</p>
          ) : (
            <Button
              type="button"
              variant="secondary"
              onClick={async () => {
                await authApi.resendVerification(submittedEmail).catch(() => undefined);
                setResent(true);
              }}
            >
              Resend the email
            </Button>
          )}
          <p className="text-muted-foreground text-sm">
            <Link href="/login" className="text-primary font-semibold underline underline-offset-4">
              Go to log in
            </Link>
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <form noValidate aria-label="Create account" onSubmit={onSubmit}>
        <CardContent className="grid gap-5 pt-6">
          <FormAlert message={errors.root?.message} />
          <Field id="register-name" label="Name" error={errors.name?.message}>
            {(props) => <Input autoComplete="name" {...props} {...register("name")} />}
          </Field>
          <Field id="register-email" label="Email" error={errors.email?.message}>
            {(props) => (
              <Input type="email" autoComplete="email" {...props} {...register("email")} />
            )}
          </Field>
          <Field
            id="register-password"
            label="Password"
            hint={`At least ${PASSWORD_MIN_LENGTH} characters.`}
            error={errors.password?.message}
          >
            {(props) => (
              <Input
                type="password"
                autoComplete="new-password"
                {...props}
                {...register("password")}
              />
            )}
          </Field>
          <Field id="register-confirm" label="Confirm password" error={errors.confirm?.message}>
            {(props) => (
              <Input
                type="password"
                autoComplete="new-password"
                {...props}
                {...register("confirm")}
              />
            )}
          </Field>
          <div className="flex gap-3">
            <input
              id="register-terms"
              type="checkbox"
              aria-invalid={errors.terms ? true : undefined}
              aria-describedby={errors.terms ? "register-terms-error" : undefined}
              className="mt-1 size-4 accent-[var(--primary)]"
              {...register("terms")}
            />
            <div>
              <label htmlFor="register-terms" className="text-sm">
                I have read the{" "}
                <Link
                  href="/terms-and-conditions"
                  className="text-primary underline underline-offset-4"
                >
                  terms
                </Link>{" "}
                and{" "}
                <Link href="/privacy-policy" className="text-primary underline underline-offset-4">
                  privacy policy
                </Link>
                . (Both are drafts pending legal review.)
              </label>
              {errors.terms ? (
                <p id="register-terms-error" className="text-error-text mt-1 text-xs font-medium">
                  {errors.terms.message}
                </p>
              ) : null}
            </div>
          </div>
        </CardContent>
        <CardFooter className="flex-col items-stretch gap-3">
          <Button type="submit" loading={isSubmitting}>
            Create account
          </Button>
          <GoogleButton label="Sign up with Google" />
          <p className="text-muted-foreground text-center text-sm">
            Already have an account?{" "}
            <Link href="/login" className="text-primary font-semibold underline underline-offset-4">
              Log in
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}

export function ForgotPasswordForm() {
  const [sent, setSent] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<EmailOnlyInput>({
    resolver: zodResolver(emailOnlySchema),
    defaultValues: { email: "" },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      await authApi.requestPasswordReset(values.email);
      setSent(true);
    } catch (error) {
      setError("root", { message: authErrorMessage(error) });
    }
  });

  if (sent) {
    return (
      <Card>
        <CardContent className="grid gap-3 pt-6">
          <p className="text-sm">
            If an account exists for that email, a reset link has been sent. The link expires in one
            hour.
          </p>
          <Link
            href="/login"
            className="text-primary text-sm font-semibold underline underline-offset-4"
          >
            Back to log in
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <form noValidate aria-label="Forgot password" onSubmit={onSubmit}>
        <CardContent className="grid gap-5 pt-6">
          <FormAlert message={errors.root?.message} />
          <Field id="forgot-email" label="Email" error={errors.email?.message}>
            {(props) => (
              <Input type="email" autoComplete="email" {...props} {...register("email")} />
            )}
          </Field>
        </CardContent>
        <CardFooter>
          <Button type="submit" loading={isSubmitting}>
            Send reset link
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

export function ResetPasswordForm({ uid, token }: { uid: string; token: string }) {
  const [done, setDone] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<NewPasswordInput>({
    resolver: zodResolver(newPasswordSchema),
    defaultValues: { password: "", confirm: "" },
  });

  if (!uid || !token) {
    return (
      <Card>
        <CardContent className="grid gap-3 pt-6">
          <p className="text-sm">This reset link is incomplete. Request a new one.</p>
          <Link
            href="/forgot-password"
            className="text-primary text-sm font-semibold underline underline-offset-4"
          >
            Request a new link
          </Link>
        </CardContent>
      </Card>
    );
  }

  const onSubmit = handleSubmit(async (values) => {
    try {
      await authApi.confirmPasswordReset(uid, token, values.password);
      setDone(true);
    } catch (error) {
      setError("root", { message: authErrorMessage(error) });
    }
  });

  if (done) {
    return (
      <Card>
        <CardContent className="grid gap-3 pt-6">
          <p className="text-sm">Your password has been updated. Log in with the new password.</p>
          <Link
            href="/login"
            className="text-primary text-sm font-semibold underline underline-offset-4"
          >
            Go to log in
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <form noValidate aria-label="Choose a new password" onSubmit={onSubmit}>
        <CardContent className="grid gap-5 pt-6">
          <FormAlert message={errors.root?.message} />
          <Field
            id="reset-password"
            label="New password"
            hint={`At least ${PASSWORD_MIN_LENGTH} characters.`}
            error={errors.password?.message}
          >
            {(props) => (
              <Input
                type="password"
                autoComplete="new-password"
                {...props}
                {...register("password")}
              />
            )}
          </Field>
          <Field id="reset-confirm" label="Confirm new password" error={errors.confirm?.message}>
            {(props) => (
              <Input
                type="password"
                autoComplete="new-password"
                {...props}
                {...register("confirm")}
              />
            )}
          </Field>
        </CardContent>
        <CardFooter>
          <Button type="submit" loading={isSubmitting}>
            Set new password
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}
