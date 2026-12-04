"use client";

import { useActionState } from "react";

import { updateApplication } from "@/app/applications/actions";
import { FieldError } from "@/app/applications/field-error";
import { type Application, toDateInput } from "@/lib/applications";
import type { FormState } from "@/lib/form-state";

const initialState: FormState = {};

const inputClass = "rounded border px-3 py-2";

export function EditForm({ application }: { application: Application }) {
  // bind() fills in the first argument (id); React passes the other two.
  const [state, formAction, isPending] = useActionState(
    updateApplication.bind(null, application.id),
    initialState,
  );
  const errors = state.fieldErrors ?? {};
  const values = state.values ?? {};
  const appliedOn = toDateInput(application.applied_at);

  return (
    <form action={formAction} className="flex flex-col gap-4">
      {state.message !== undefined && (
        <p className="rounded bg-red-50 p-3 text-sm text-red-800">
          {state.message}
        </p>
      )}

      <input type="hidden" name="original_applied_at" value={appliedOn} />

      <label className="flex flex-col gap-1">
        Applied on
        <input
          name="applied_at"
          type="date"
          required
          defaultValue={values.applied_at ?? appliedOn}
          className={inputClass}
        />
        <FieldError message={errors.applied_at} />
      </label>

      <label className="flex flex-col gap-1">
        Notes
        <textarea
          name="notes"
          rows={4}
          defaultValue={values.notes ?? application.notes ?? ""}
          className={inputClass}
        />
        <FieldError message={errors.notes} />
      </label>

      <button
        type="submit"
        disabled={isPending}
        className="self-start rounded-full bg-black px-4 py-2 text-white disabled:opacity-50"
      >
        {isPending ? "Saving…" : "Save changes"}
      </button>
    </form>
  );
}
