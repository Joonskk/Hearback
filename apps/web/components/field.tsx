import type { ReactNode } from "react";

import { FieldError } from "@/app/applications/field-error";

/** A label above its input, with an optional hint and error. */
export function Field({
  label,
  hint,
  error,
  children,
}: {
  label: string;
  hint?: string;
  error?: string;
  children: ReactNode;
}) {
  return (
    <label className="flex flex-col gap-1.5 text-sm font-medium">
      <span>
        {label}
        {hint !== undefined && (
          <span className="ml-2 font-normal text-muted">{hint}</span>
        )}
      </span>
      {children}
      <FieldError message={error} />
    </label>
  );
}
