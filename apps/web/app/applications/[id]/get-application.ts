import "server-only";

import { notFound } from "next/navigation";

import { apiFetch } from "@/lib/api";
import { ApiError } from "@/lib/api-error";
import type { ApplicationDetail } from "@/lib/applications";

/** Loads one application, or shows the 404 page if it isn't yours or doesn't exist. */
export async function getApplication(id: string): Promise<ApplicationDetail> {
  try {
    return await apiFetch<ApplicationDetail>(`/applications/${id}`);
  } catch (error) {
    // 404: not yours or doesn't exist. 422: the id isn't a valid UUID.
    if (
      error instanceof ApiError &&
      (error.status === 404 || error.status === 422)
    ) {
      notFound();
    }
    throw error;
  }
}
