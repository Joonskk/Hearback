"use client";

import { useActionState } from "react";

import { FieldError } from "@/app/applications/field-error";
import { renameResume } from "@/app/resumes/actions";
import { field, primaryButton } from "@/components/styles";
import type { FormState } from "@/lib/form-state";
import { MAX_RESUME_NAME_LENGTH } from "@/lib/resumes";

const initialState: FormState = {};

export function RenameForm({ id, name }: { id: string; name: string }) {
  const [state, formAction, isPending] = useActionState(
    renameResume.bind(null, id),
    initialState,
  );

  return (
    <details className="text-sm">
      <summary className="self-start text-muted">Rename</summary>
      <form action={formAction} className="mt-3 flex flex-col gap-2">
        <div className="flex gap-2">
          <input
            name="name"
            aria-label="Resume name"
            defaultValue={name}
            required
            maxLength={MAX_RESUME_NAME_LENGTH}
            className={field}
          />
          <button type="submit" disabled={isPending} className={primaryButton}>
            {isPending ? "Saving…" : "Save"}
          </button>
        </div>
        <FieldError message={state.fieldErrors?.name ?? state.message} />
      </form>
    </details>
  );
}
