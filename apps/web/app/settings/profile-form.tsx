"use client";

import {
  type SubmitEvent,
  startTransition,
  useActionState,
  useState,
} from "react";

import { saveProfile } from "@/app/settings/actions";
import { ErrorBox } from "@/components/error-box";
import { Field } from "@/components/field";
import { card, field, primaryButton } from "@/components/styles";
import type { FormState } from "@/lib/form-state";
import {
  CITIZENSHIPS,
  type UserProfile,
  VISA_STATUSES,
  yesNo,
} from "@/lib/profile";

const initialState: FormState = {};

export function ProfileForm({ profile }: { profile: UserProfile }) {
  const [state, saveAction, isPending] = useActionState(
    saveProfile,
    initialState,
  );
  const [citizenship, setCitizenship] = useState(profile.citizenship ?? "");

  // Not <form action>: React would empty the menus after each save.
  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    startTransition(() => saveAction(formData));
  }

  return (
    <form onSubmit={handleSubmit} className={`${card} flex flex-col gap-5`}>
      <h2 className="text-2xl">Work authorization</h2>
      <p className="text-muted">
        Some jobs don&apos;t sponsor visas, and some require U.S. citizenship.
        Your answers will help Hearback spot them. Only you can see them, and
        you can leave them empty.
      </p>
      <ErrorBox message={state.message} />

      <Field label="Are you legally authorized to work in the U.S.?">
        <YesNoMenu name="work_authorized" saved={profile.work_authorized} />
      </Field>

      <Field label="Do you now, or will you in the future, require visa sponsorship?">
        <YesNoMenu name="needs_sponsorship" saved={profile.needs_sponsorship} />
      </Field>

      <Field label="Are you a U.S. citizen?">
        <select
          name="citizenship"
          value={citizenship}
          onChange={(event) => setCitizenship(event.target.value)}
          className={field}
        >
          <option value="">Not answered</option>
          {CITIZENSHIPS.map(({ value, label }) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </Field>

      {citizenship === "neither" && (
        <Field label="Which visa status do you put on job applications?">
          <select
            name="visa_status"
            defaultValue={profile.visa_status ?? ""}
            className={field}
          >
            <option value="">Not answered</option>
            {VISA_STATUSES.map(({ value, label }) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
      )}

      <div className="flex items-center gap-3">
        <button type="submit" disabled={isPending} className={primaryButton}>
          {isPending ? "Saving…" : "Save"}
        </button>
        <p role="status" className="text-sm text-muted">
          {state.saved === true && !isPending && "Saved"}
        </p>
      </div>
    </form>
  );
}

function YesNoMenu({ name, saved }: { name: string; saved: boolean | null }) {
  return (
    <select name={name} defaultValue={yesNo(saved)} className={field}>
      <option value="">Not answered</option>
      <option value="yes">Yes</option>
      <option value="no">No</option>
    </select>
  );
}
