import { ApiError } from "@/lib/api-error";

/**
 * What a form's Server Action returns: if it was saved, a message for the whole form,
 * one per field, and the values the user typed.
 */
export type FormState = {
  saved?: boolean;
  message?: string;
  fieldErrors?: Record<string, string>;
  values?: Record<string, string>;
};

/**
 * Turns FastAPI's 422 details into { field: message }.
 * Each detail looks like { loc: ["body", "company_name"], msg: "..." }.
 */
export function fieldErrorsFrom(details: unknown): Record<string, string> {
  const fieldErrors: Record<string, string> = {};
  if (!Array.isArray(details)) {
    return fieldErrors;
  }
  for (const detail of details) {
    const field = detail?.loc?.[1];
    if (typeof field === "string" && typeof detail.msg === "string") {
      fieldErrors[field] = detail.msg;
    }
  }
  return fieldErrors;
}

/** Converts an API error into form state. Anything else is re-thrown so error.tsx shows it. */
export function formStateFrom(error: unknown): FormState {
  if (!(error instanceof ApiError)) {
    throw error;
  }
  if (error.status === 422) {
    return {
      message: "Please fix the fields below.",
      fieldErrors: fieldErrorsFrom(error.details),
    };
  }
  return { message: error.message };
}
