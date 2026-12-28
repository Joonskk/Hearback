"use client";

import Link from "next/link";
import { useActionState } from "react";

import { updateApplication } from "@/app/applications/actions";
import { ErrorBox } from "@/components/error-box";
import { Field } from "@/components/field";
import {
  card,
  field,
  primaryButton,
  secondaryButton,
} from "@/components/styles";
import { type Application, toDateInput } from "@/lib/applications";
import type { FormState } from "@/lib/form-state";

const initialState: FormState = {};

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
    <form action={formAction} className={`${card} flex flex-col gap-5`}>
      <ErrorBox message={state.message} />

      <input type="hidden" name="original_applied_at" value={appliedOn} />

      <Field label="Applied on" error={errors.applied_at}>
        <input
          name="applied_at"
          type="date"
          required
          defaultValue={values.applied_at ?? appliedOn}
          className={field}
        />
      </Field>

      <Field label="Location" hint="Optional" error={errors.location}>
        <input
          name="location"
          maxLength={200}
          placeholder="San Jose, CA"
          defaultValue={values.location ?? application.location ?? ""}
          className={field}
        />
      </Field>

      <Field label="Notes" error={errors.notes}>
        <textarea
          name="notes"
          rows={6}
          defaultValue={values.notes ?? application.notes ?? ""}
          className={field}
        />
      </Field>

      <div className="flex gap-2">
        <button type="submit" disabled={isPending} className={primaryButton}>
          {isPending ? "Saving…" : "Save changes"}
        </button>
        <Link
          href={`/applications/${application.id}`}
          className={secondaryButton}
        >
          Cancel
        </Link>
      </div>
    </form>
  );
}
