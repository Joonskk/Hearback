"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { apiFetch } from "@/lib/api";
import {
  applicationsPath,
  type ApplicationPage,
  fromDateInput,
} from "@/lib/applications";
import { type FormState, formStateFrom } from "@/lib/form-state";
import type { Status } from "@/lib/status";

/** Reads a text field; an empty box becomes null. */
function textField(formData: FormData, name: string): string | null {
  const value = formData.get(name);
  if (typeof value !== "string" || value.trim() === "") {
    return null;
  }
  return value.trim();
}

/** Everything the user typed, so the form can show it again after an error. */
function submittedValues(formData: FormData): Record<string, string> {
  const values: Record<string, string> = {};
  formData.forEach((value, name) => {
    if (typeof value === "string") {
      values[name] = value;
    }
  });
  return values;
}

/** Called from the browser's "Load more" button; runs on the server. */
export async function loadMoreApplications(
  status: Status | undefined,
  cursor: string,
): Promise<ApplicationPage> {
  return apiFetch<ApplicationPage>(applicationsPath(status, cursor));
}

export async function createApplication(
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  const appliedOn = textField(formData, "applied_at");
  const body = {
    company_name: textField(formData, "company_name") ?? "",
    title: textField(formData, "title") ?? "",
    url: textField(formData, "url"),
    source: textField(formData, "source") ?? "manual",
    // Left out when blank, so the API uses "now".
    applied_at: appliedOn === null ? undefined : fromDateInput(appliedOn),
    location: textField(formData, "location"),
    notes: textField(formData, "notes"),
    description: textField(formData, "description"),
  };

  try {
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify(body),
    });
  } catch (error) {
    return { ...formStateFrom(error), values: submittedValues(formData) };
  }

  // redirect() works by throwing, so it must stay outside the try/catch.
  revalidatePath("/applications");
  redirect("/applications");
}

export async function updateApplication(
  id: string,
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  const body: {
    location: string | null;
    notes: string | null;
    applied_at?: string;
  } = {
    location: textField(formData, "location"),
    notes: textField(formData, "notes"),
  };
  // Only send the date if it changed, so the original time of day is kept.
  const appliedOn = textField(formData, "applied_at");
  if (appliedOn !== null && appliedOn !== formData.get("original_applied_at")) {
    body.applied_at = fromDateInput(appliedOn);
  }

  try {
    await apiFetch(`/applications/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    });
  } catch (error) {
    return { ...formStateFrom(error), values: submittedValues(formData) };
  }

  revalidatePath("/applications");
  revalidatePath(`/applications/${id}`);
  redirect(`/applications/${id}`);
}

export async function deleteApplication(id: string): Promise<void> {
  await apiFetch(`/applications/${id}`, { method: "DELETE" });
  revalidatePath("/applications");
  redirect("/applications");
}

export async function changeStatus(
  id: string,
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  // The clicked button's name="to_status" value is sent with the form.
  const body = {
    to_status: textField(formData, "to_status"),
    note: textField(formData, "note"),
  };

  try {
    await apiFetch(`/applications/${id}/status`, {
      method: "POST",
      body: JSON.stringify(body),
    });
  } catch (error) {
    return { ...formStateFrom(error), values: submittedValues(formData) };
  }

  // No redirect: stay on the page, which re-renders with the new status and history.
  revalidatePath("/applications");
  revalidatePath(`/applications/${id}`);
  return {};
}
