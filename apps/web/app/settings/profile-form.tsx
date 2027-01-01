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
import { Select } from "@/components/select";
import { card, primaryButton } from "@/components/styles";
import type { FormState } from "@/lib/form-state";
import {
  CITIZENSHIPS,
  type UserProfile,
  VISA_STATUSES,
  yesNo,
} from "@/lib/profile";

const initialState: FormState = {};

const YES_NO = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
];

export function ProfileForm({ profile }: { profile: UserProfile }) {
  const [state, saveAction, isPending] = useActionState(
    saveProfile,
    initialState,
  );
  const [citizenship, setCitizenship] = useState(profile.citizenship ?? "");

  // Not <form action>: React would empty the form after each save.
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

      <YesNoQuestion
        label="Are you legally authorized to work in the U.S.?"
        name="work_authorized"
        saved={profile.work_authorized}
      />
      <YesNoQuestion
        label="Do you now, or will you in the future, require visa sponsorship?"
        name="needs_sponsorship"
        saved={profile.needs_sponsorship}
      />

      <Field label="Are you a U.S. citizen?">
        <Select
          name="citizenship"
          value={citizenship}
          onChange={(event) => setCitizenship(event.target.value)}
        >
          <option value="">Not answered</option>
          {CITIZENSHIPS.map(({ value, label }) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>
      </Field>

      {citizenship === "neither" && (
        <Field label="Which visa status do you put on job applications?">
          <Select name="visa_status" defaultValue={profile.visa_status ?? ""}>
            <option value="">Not answered</option>
            {VISA_STATUSES.map(({ value, label }) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </Select>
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

/** Pressing the chosen button again clears the answer. */
function YesNoQuestion({
  label,
  name,
  saved,
}: {
  label: string;
  name: string;
  saved: boolean | null;
}) {
  const [value, setValue] = useState(yesNo(saved));

  return (
    <fieldset className="text-sm font-medium">
      <legend className="mb-1.5">{label}</legend>
      <input type="hidden" name={name} value={value} />
      <div className="flex gap-2">
        {YES_NO.map((option) => {
          const isChosen = value === option.value;
          return (
            <button
              key={option.value}
              type="button"
              aria-pressed={isChosen}
              onClick={() => setValue(isChosen ? "" : option.value)}
              className={`rounded-lg border px-4 py-1.5 ${isChosen ? "border-brand/40 bg-soft text-soft-ink" : "bg-card hover:bg-panel"}`}
            >
              {option.label}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
