"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input, Select } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { careerApi } from "@/services/career-api";
import type { CareerProfile, WorkMode } from "@/types/career";

const WORK_MODES: { value: WorkMode; label: string }[] = [
  { value: "any", label: "Any" },
  { value: "remote", label: "Remote" },
  { value: "hybrid", label: "Hybrid" },
  { value: "onsite", label: "On site" },
];

function listToText(items: string[]): string {
  return items.join(", ");
}

/** Splits a comma-separated field into trimmed, non-empty values. */
export function textToList(text: string): string[] {
  return text
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function ProfileForm() {
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [title, setTitle] = useState("");
  const [years, setYears] = useState("");
  const [roles, setRoles] = useState("");
  const [locations, setLocations] = useState("");
  const [workMode, setWorkMode] = useState<WorkMode>("any");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    careerApi
      .profile()
      .then((data) => {
        if (!active) return;
        setProfile(data);
        setTitle(data.current_title);
        setYears(data.years_experience === null ? "" : String(data.years_experience));
        setRoles(listToText(data.target_roles));
        setLocations(listToText(data.preferred_locations));
        setWorkMode(data.work_mode);
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "Could not load your career profile."));
      });
    return () => {
      active = false;
    };
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const updated = await careerApi.updateProfile({
        current_title: title.trim(),
        years_experience: years === "" ? null : Number(years),
        target_roles: textToList(roles),
        preferred_locations: textToList(locations),
        work_mode: workMode,
      });
      setProfile(updated);
      setSaved(true);
    } catch (err: unknown) {
      setSaveError(errorMessage(err, "Your profile could not be saved."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Career profile</CardTitle>
        <CardDescription>
          Used to suggest roadmap targets. Target roles and locations are free text, up to 10 each.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {loadError ? <ErrorState description={loadError} /> : null}
        {!loadError && !profile ? <Skeleton className="h-64 w-full" /> : null}
        {profile ? (
          <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field id="profile-title" label="Current title">
                {(props) => (
                  <Input
                    {...props}
                    value={title}
                    maxLength={120}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                )}
              </Field>
              <Field id="profile-years" label="Years of experience">
                {(props) => (
                  <Input
                    {...props}
                    type="number"
                    min={0}
                    max={60}
                    value={years}
                    onChange={(e) => setYears(e.target.value)}
                  />
                )}
              </Field>
              <Field id="profile-roles" label="Target roles" hint="Separate with commas.">
                {(props) => (
                  <Input {...props} value={roles} onChange={(e) => setRoles(e.target.value)} />
                )}
              </Field>
              <Field
                id="profile-locations"
                label="Preferred locations"
                hint="Separate with commas."
              >
                {(props) => (
                  <Input
                    {...props}
                    value={locations}
                    onChange={(e) => setLocations(e.target.value)}
                  />
                )}
              </Field>
              <Field id="profile-mode" label="Work mode">
                {(props) => (
                  <Select
                    {...props}
                    value={workMode}
                    onChange={(e) => setWorkMode(e.target.value as WorkMode)}
                  >
                    {WORK_MODES.map((mode) => (
                      <option key={mode.value} value={mode.value}>
                        {mode.label}
                      </option>
                    ))}
                  </Select>
                )}
              </Field>
            </div>
            {saveError ? <ErrorState description={saveError} /> : null}
            <div className="flex items-center gap-3">
              <Button type="submit" loading={saving}>
                Save profile
              </Button>
              {saved ? (
                <span role="status" className="text-sm">
                  Saved.
                </span>
              ) : null}
            </div>
          </form>
        ) : null}
      </CardContent>
    </Card>
  );
}
