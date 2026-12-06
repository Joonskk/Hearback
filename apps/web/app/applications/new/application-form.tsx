"use client";

import { useActionState } from "react";

import { createApplication } from "@/app/applications/actions";
import { FieldError } from "@/app/applications/field-error";
import { JOB_SOURCES } from "@/lib/applications";
import type { FormState } from "@/lib/form-state";

const initialState: FormState = {};

const inputClass = "rounded border px-3 py-2";

export function ApplicationForm() {
  const [state, formAction, isPending] = useActionState(
    createApplication,
    initialState,
  );
  const errors = state.fieldErrors ?? {};
  const values = state.values ?? {};

  return (
    <form action={formAction} className="flex flex-col gap-4">
      {state.message !== undefined && (
        <p className="rounded bg-red-50 p-3 text-sm text-red-800">
          {state.message}
        </p>
      )}

      <label className="flex flex-col gap-1">
        Company
        <input
          name="company_name"
          defaultValue={values.company_name}
          required
          className={inputClass}
        />
        <FieldError message={errors.company_name} />
      </label>

      <label className="flex flex-col gap-1">
        Job title
        <input
          name="title"
          defaultValue={values.title}
          required
          className={inputClass}
        />
        <FieldError message={errors.title} />
      </label>

      <label className="flex flex-col gap-1">
        Job posting URL
        <input
          name="url"
          defaultValue={values.url}
          type="url"
          className={inputClass}
        />
        <FieldError message={errors.url} />
      </label>

      <label className="flex flex-col gap-1">
        Source
        <select
          name="source"
          defaultValue={values.source ?? "manual"}
          className={inputClass}
        >
          {JOB_SOURCES.map((source) => (
            <option key={source} value={source}>
              {source}
            </option>
          ))}
        </select>
        <FieldError message={errors.source} />
      </label>

      <label className="flex flex-col gap-1">
        Applied on (leave blank for today)
        <input
          name="applied_at"
          defaultValue={values.applied_at}
          type="date"
          className={inputClass}
        />
        <FieldError message={errors.applied_at} />
      </label>

      <label className="flex flex-col gap-1">
        Notes
        <textarea
          name="notes"
          defaultValue={values.notes}
          rows={3}
          className={inputClass}
        />
        <FieldError message={errors.notes} />
      </label>

      <label className="flex flex-col gap-1">
        Job description (optional, paste it from the posting)
        <textarea
          name="description"
          rows={8}
          defaultValue={values.description}
          className={inputClass}
        />
        <FieldError message={errors.description} />
      </label>

      <button
        type="submit"
        disabled={isPending}
        className="self-start rounded-full bg-black px-4 py-2 text-white disabled:opacity-50"
      >
        {isPending ? "Saving…" : "Save"}
      </button>
    </form>
  );
}
