"use client";

import { useActionState } from "react";

import { FieldError } from "@/app/applications/field-error";
import { renameResume } from "@/app/resumes/actions";
import type { FormState } from "@/lib/form-state";

const initialState: FormState = {};

export function RenameForm({ id, name }: { id: string; name: string }) {
  const [state, formAction, isPending] = useActionState(
    renameResume.bind(null, id),
    initialState,
  );

  return (
    <details className="text-sm">
      <summary className="cursor-pointer text-zinc-600">Rename</summary>
      <form action={formAction} className="mt-2 flex flex-col gap-2">
        <div className="flex gap-2">
          <input
            name="name"
            defaultValue={name}
            required
            maxLength={100}
            className="flex-1 rounded border px-3 py-1"
          />
          <button
            type="submit"
            disabled={isPending}
            className="rounded-full bg-black px-3 py-1 text-white disabled:opacity-50"
          >
            {isPending ? "Saving…" : "Save"}
          </button>
        </div>
        <FieldError message={state.fieldErrors?.name ?? state.message} />
      </form>
    </details>
  );
}
