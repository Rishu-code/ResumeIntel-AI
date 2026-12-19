"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, Input } from "@/components/ui/form";
import { passwordChangeSchema, type PasswordChangeInput } from "@/features/forms/schemas";
import { authErrorMessage } from "@/lib/auth-messages";
import { showToast } from "@/stores/toast-store";
import { authApi, downloadAccountData, type ProfilePatch } from "@/services/auth-api";
import type { Account } from "@/types/auth";

function ProfileCard({ account }: { account: Account }) {
  const [saving, setSaving] = useState(false);
  const [values, setValues] = useState<ProfilePatch>({
    display_name: account.display_name,
    headline: account.headline,
    location: account.location,
    timezone: account.timezone,
    marketing_opt_in: account.marketing_opt_in,
  });

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    try {
      await authApi.updateProfile(values);
      showToast("Profile saved.", "success");
    } catch (error) {
      showToast(authErrorMessage(error), "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Profile</CardTitle>
      </CardHeader>
      <form aria-label="Profile" onSubmit={save}>
        <CardContent className="grid gap-4">
          <p className="text-muted-foreground text-sm">Signed in as {account.email}.</p>
          <Field id="profile-name" label="Display name">
            {(props) => (
              <Input
                {...props}
                maxLength={80}
                value={values.display_name ?? ""}
                onChange={(e) => setValues({ ...values, display_name: e.target.value })}
              />
            )}
          </Field>
          <Field id="profile-headline" label="Headline">
            {(props) => (
              <Input
                {...props}
                maxLength={120}
                value={values.headline ?? ""}
                onChange={(e) => setValues({ ...values, headline: e.target.value })}
              />
            )}
          </Field>
          <Field id="profile-location" label="Location">
            {(props) => (
              <Input
                {...props}
                maxLength={120}
                value={values.location ?? ""}
                onChange={(e) => setValues({ ...values, location: e.target.value })}
              />
            )}
          </Field>
          <Field id="profile-timezone" label="Time zone" hint="For example Europe/London or UTC.">
            {(props) => (
              <Input
                {...props}
                maxLength={64}
                value={values.timezone ?? ""}
                onChange={(e) => setValues({ ...values, timezone: e.target.value })}
              />
            )}
          </Field>
          <label className="flex items-center gap-3 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-[var(--primary)]"
              checked={Boolean(values.marketing_opt_in)}
              onChange={(e) => setValues({ ...values, marketing_opt_in: e.target.checked })}
            />
            Send me product updates (optional)
          </label>
        </CardContent>
        <CardFooter>
          <Button type="submit" loading={saving}>
            Save profile
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

function PasswordCard() {
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<PasswordChangeInput>({
    resolver: zodResolver(passwordChangeSchema),
    defaultValues: { current_password: "", new_password: "", confirm: "" },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      await authApi.changePassword(values.current_password, values.new_password);
      reset();
      showToast("Password changed. Other devices have been signed out.", "success");
    } catch (error) {
      setError("root", { message: authErrorMessage(error) });
    }
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Change password</CardTitle>
      </CardHeader>
      <form noValidate aria-label="Change password" onSubmit={onSubmit}>
        <CardContent className="grid gap-4">
          {errors.root ? (
            <p role="alert" className="text-error-text text-sm font-medium">
              {errors.root.message}
            </p>
          ) : null}
          <Field id="pw-current" label="Current password" error={errors.current_password?.message}>
            {(props) => (
              <Input
                type="password"
                autoComplete="current-password"
                {...props}
                {...register("current_password")}
              />
            )}
          </Field>
          <Field id="pw-new" label="New password" error={errors.new_password?.message}>
            {(props) => (
              <Input
                type="password"
                autoComplete="new-password"
                {...props}
                {...register("new_password")}
              />
            )}
          </Field>
          <Field id="pw-confirm" label="Confirm new password" error={errors.confirm?.message}>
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
            Update password
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

function PrivacyCard() {
  const [exporting, setExporting] = useState(false);
  async function exportData() {
    setExporting(true);
    try {
      await downloadAccountData();
    } catch (error) {
      showToast(authErrorMessage(error), "error");
    } finally {
      setExporting(false);
    }
  }
  return (
    <Card>
      <CardHeader>
        <CardTitle>Your data</CardTitle>
      </CardHeader>
      <CardContent className="grid gap-3">
        <p className="text-sm">
          Download everything your account holds as a JSON file: profile, resumes and versions,
          skills, job descriptions, interview and chat history, and subscription records.
        </p>
      </CardContent>
      <CardFooter>
        <Button type="button" variant="secondary" loading={exporting} onClick={exportData}>
          Download my data
        </Button>
      </CardFooter>
    </Card>
  );
}

function DeleteAccountCard() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function remove(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await authApi.deleteAccount(password);
      router.replace("/");
      router.refresh();
    } catch (err) {
      setError(authErrorMessage(err));
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Delete account</CardTitle>
      </CardHeader>
      <form aria-label="Delete account" onSubmit={remove}>
        <CardContent className="grid gap-4">
          <p className="text-sm">
            This permanently deletes your account, resumes, analyses and history. It cannot be
            undone. Download your data first if you want a copy.
          </p>
          {error ? (
            <p role="alert" className="text-error-text text-sm font-medium">
              {error}
            </p>
          ) : null}
          <Field id="delete-password" label="Confirm with your password">
            {(props) => (
              <Input
                {...props}
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            )}
          </Field>
          <label className="flex items-start gap-3 text-sm">
            <input
              type="checkbox"
              className="mt-1 size-4 accent-[var(--error)]"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            I understand that deleting my account cannot be undone.
          </label>
        </CardContent>
        <CardFooter>
          <Button type="submit" variant="danger" disabled={!confirmed || !password} loading={busy}>
            Delete my account
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

export function AccountSettings({ account }: { account: Account }) {
  return (
    <div className="grid max-w-2xl gap-6">
      <div>
        <h1 className="text-2xl font-bold">Account settings</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Plan: <strong>{account.plan}</strong>
          {account.admin_role ? (
            <>
              {" "}
              · Role: <strong>{account.admin_role.replace("_", " ")}</strong>
            </>
          ) : null}
        </p>
      </div>
      <ProfileCard account={account} />
      <PasswordCard />
      <PrivacyCard />
      <DeleteAccountCard />
    </div>
  );
}
