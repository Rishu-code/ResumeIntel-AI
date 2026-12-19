"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Field, Input } from "@/components/ui/form";
import {
  loginSchema,
  registerSchema,
  type LoginInput,
  type RegisterInput,
} from "@/features/forms/schemas";
import { showToast } from "@/stores/toast-store";

const notConnected = "Accounts are not connected yet. Nothing was submitted or stored.";

export function LoginForm() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  return (
    <Card>
      <form
        noValidate
        aria-label="Log in"
        onSubmit={handleSubmit(() => showToast(notConnected, "info"))}
      >
        <CardContent className="grid gap-5 pt-6">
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
        </CardContent>
        <CardFooter className="flex-col items-stretch">
          <Button type="submit" loading={isSubmitting}>
            Log in
          </Button>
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
  const {
    register,
    handleSubmit,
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

  return (
    <Card>
      <form
        noValidate
        aria-label="Create account"
        onSubmit={handleSubmit(() => showToast(notConnected, "info"))}
      >
        <CardContent className="grid gap-5 pt-6">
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
            hint="At least 8 characters."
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
        <CardFooter className="flex-col items-stretch">
          <Button type="submit" loading={isSubmitting}>
            Create account
          </Button>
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
