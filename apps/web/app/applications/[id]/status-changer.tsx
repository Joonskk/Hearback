"use client";

import { useActionState } from "react";

import { changeStatus } from "@/app/applications/actions";
import type { FormState } from "@/lib/form-state";
import {
  correctionStatuses,
  NEXT_STATUSES,
  type Status,
  statusLabel,
} from "@/lib/status";

const initialState: FormState = {};

type Props = {
  id: string;
  status: Status;
};

export function StatusChanger({ id, status }: Props) {
  const [state, formAction, isPending] = useActionState(
    changeStatus.bind(null, id),
    initialState,
  );
  const nextStatuses = NEXT_STATUSES[status];

  return (
    <form
      action={formAction}
      className="flex flex-col gap-3 rounded border p-4"
    >
      <h2 className="font-medium">Change status</h2>

      {state.message !== undefined && (
        <p className="rounded bg-red-50 p-3 text-sm text-red-800">
          {state.message}
        </p>
      )}

      <textarea
        name="note"
        rows={2}
        placeholder="Optional note, e.g. 'Recruiter emailed to schedule'"
        defaultValue={state.values?.note}
        className="rounded border px-3 py-2 text-sm"
      />

      {nextStatuses.length === 0 ? (
        <p className="text-sm text-zinc-500">
          {statusLabel(status)} is a final status.
        </p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {nextStatuses.map((next) => (
            <button
              key={next}
              type="submit"
              name="to_status"
              value={next}
              disabled={isPending}
              className="rounded-full bg-black px-3 py-1 text-sm text-white disabled:opacity-50"
            >
              Move to {statusLabel(next)}
            </button>
          ))}
        </div>
      )}

      <details className="text-sm">
        <summary className="cursor-pointer text-zinc-600">
          Fix a mistake (shows as a correction in the history)
        </summary>
        <div className="mt-2 flex flex-wrap gap-2">
          {correctionStatuses(status).map((other) => (
            <button
              key={other}
              type="submit"
              name="to_status"
              value={other}
              disabled={isPending}
              className="rounded-full border px-3 py-1 disabled:opacity-50"
            >
              {statusLabel(other)}
            </button>
          ))}
        </div>
      </details>
    </form>
  );
}
