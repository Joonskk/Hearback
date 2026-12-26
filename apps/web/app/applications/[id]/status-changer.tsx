"use client";

import { useActionState } from "react";

import { changeStatus } from "@/app/applications/actions";
import { StatusBadge } from "@/app/applications/status-badge";
import { ErrorBox } from "@/components/error-box";
import {
  card,
  field,
  primaryButton,
  secondaryButton,
} from "@/components/styles";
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
    <form action={formAction} className={`${card} flex flex-col gap-4`}>
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-2xl">Status</h2>
        <StatusBadge status={status} />
      </div>

      <ErrorBox message={state.message} />

      <textarea
        name="note"
        rows={2}
        aria-label="Note about the status change"
        placeholder="Add a note (optional)"
        defaultValue={state.values?.note}
        className={`${field} text-sm`}
      />

      {nextStatuses.length === 0 ? (
        <p className="text-sm text-muted">
          {statusLabel(status)} is a final status.
        </p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {nextStatuses.map((next, index) => (
            <button
              key={next}
              type="submit"
              name="to_status"
              value={next}
              disabled={isPending}
              className={index === 0 ? primaryButton : secondaryButton}
            >
              Move to {statusLabel(next)}
            </button>
          ))}
        </div>
      )}

      <details className="text-sm">
        <summary className="text-muted">Fix a mistake</summary>
        <p className="mt-2 text-muted">
          Set any status. The history shows it as a correction.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {correctionStatuses(status).map((other) => (
            <button
              key={other}
              type="submit"
              name="to_status"
              value={other}
              disabled={isPending}
              className={secondaryButton}
            >
              {statusLabel(other)}
            </button>
          ))}
        </div>
      </details>
    </form>
  );
}
