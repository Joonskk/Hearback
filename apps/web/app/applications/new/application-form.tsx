"use client";

import { useActionState } from "react";

import { createApplication } from "@/app/applications/actions";
import { ErrorBox } from "@/components/error-box";
import { Field } from "@/components/field";
import { card, field, primaryButton } from "@/components/styles";
import { JOB_SOURCES, jobSourceLabel, localToday } from "@/lib/applications";
import type { FormState } from "@/lib/form-state";

const initialState: FormState = {};

/** Fills in "today" here in the browser: the server is in another time zone. */
function saveApplication(
  previous: FormState,
  formData: FormData,
): Promise<FormState> {
  if (formData.get("applied_at") === "") {
    formData.set("applied_at", localToday());
  }
  return createApplication(previous, formData);
}

export function ApplicationForm() {
  const [state, formAction, isPending] = useActionState(
    saveApplication,
    initialState,
  );
  const errors = state.fieldErrors ?? {};
  const values = state.values ?? {};

  return (
    <form action={formAction} className={`${card} flex flex-col gap-5`}>
      <ErrorBox message={state.message} />

      <Field label="Company" error={errors.company_name}>
        <input
          name="company_name"
          defaultValue={values.company_name}
          required
          className={field}
        />
      </Field>

      <Field label="Job title" error={errors.title}>
        <input
          name="title"
          defaultValue={values.title}
          required
          className={field}
        />
      </Field>

      <Field label="Location" hint="Optional" error={errors.location}>
        <input
          name="location"
          defaultValue={values.location}
          maxLength={200}
          placeholder="San Jose, CA"
          className={field}
        />
      </Field>

      <Field label="Job posting URL" hint="Optional" error={errors.url}>
        <input
          name="url"
          defaultValue={values.url}
          type="url"
          placeholder="https://"
          className={field}
        />
      </Field>

      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Source" error={errors.source}>
          <select
            name="source"
            defaultValue={values.source ?? "manual"}
            className={field}
          >
            {JOB_SOURCES.map((source) => (
              <option key={source} value={source}>
                {jobSourceLabel(source)}
              </option>
            ))}
          </select>
        </Field>

        <Field
          label="Applied on"
          hint="Blank means today"
          error={errors.applied_at}
        >
          <input
            name="applied_at"
            defaultValue={values.applied_at}
            type="date"
            className={field}
          />
        </Field>
      </div>

      <Field label="Notes" hint="Optional" error={errors.notes}>
        <textarea
          name="notes"
          defaultValue={values.notes}
          rows={3}
          className={field}
        />
      </Field>

      <Field
        label="Job description"
        hint="Paste it so you can ask about it later"
        error={errors.description}
      >
        <textarea
          name="description"
          rows={8}
          defaultValue={values.description}
          className={field}
        />
      </Field>

      <button
        type="submit"
        disabled={isPending}
        className={`${primaryButton} self-start`}
      >
        {isPending ? "Saving…" : "Save application"}
      </button>
    </form>
  );
}
