"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Field, Input, Textarea } from "@/components/ui/form";
import { contactSchema, type ContactInput } from "@/features/forms/schemas";
import { showToast } from "@/stores/toast-store";

/**
 * Contact form. Validation runs in the browser. Sending is not connected to a backend yet,
 * so a valid submission says the message was NOT sent. It never pretends to succeed.
 */
export function ContactForm() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ContactInput>({
    resolver: zodResolver(contactSchema),
    defaultValues: { name: "", email: "", topic: "general", message: "" },
  });

  return (
    <Card>
      <form
        noValidate
        onSubmit={handleSubmit(() => {
          showToast("Sending is not connected yet. Your message was not sent.", "error");
        })}
        aria-label="Contact ResumeIntel AI"
      >
        <CardContent className="grid gap-5 pt-6">
          <Field id="contact-name" label="Name" error={errors.name?.message}>
            {(props) => <Input autoComplete="name" {...props} {...register("name")} />}
          </Field>
          <Field id="contact-email" label="Email" error={errors.email?.message}>
            {(props) => (
              <Input type="email" autoComplete="email" {...props} {...register("email")} />
            )}
          </Field>
          <Field id="contact-topic" label="Topic" error={errors.topic?.message}>
            {(props) => (
              <select
                className="border-border bg-card focus-visible:ring-ring h-10 w-full rounded-lg border px-3 text-sm focus-visible:ring-2 focus-visible:outline-none"
                {...props}
                {...register("topic")}
              >
                <option value="general">General question</option>
                <option value="bug">Report a problem</option>
                <option value="privacy">Privacy request</option>
                <option value="partnership">Partnership</option>
              </select>
            )}
          </Field>
          <Field
            id="contact-message"
            label="Message"
            hint="Do not include your full resume or other sensitive personal data in this form."
            error={errors.message?.message}
          >
            {(props) => <Textarea {...props} {...register("message")} />}
          </Field>
        </CardContent>
        <CardFooter>
          <Button type="submit" loading={isSubmitting}>
            Send message
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}
