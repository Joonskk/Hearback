"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { apiFetch } from "@/lib/api";
import { ApiError } from "@/lib/api-error";
import { type FormState, formStateFrom } from "@/lib/form-state";
import type { ResumeDetail, UploadTarget } from "@/lib/resumes";

/**
 * What these actions return. Either it worked (ok: true, with the data) or it didn't
 * (ok: false, with a message for the user). TypeScript makes the caller check `ok`
 * before it can read the data.
 */
export type ActionResult<T> =
  { ok: true; data: T } | { ok: false; message: string };

/** Step 1: asks the API for a presigned S3 URL. Only the file's details are sent here, not the file. */
export async function startResumeUpload(
  name: string,
  filename: string,
  sizeBytes: number,
): Promise<ActionResult<UploadTarget>> {
  try {
    const target = await apiFetch<UploadTarget>("/resumes/upload-url", {
      method: "POST",
      body: JSON.stringify({
        name,
        filename,
        content_type: "application/pdf",
        size_bytes: sizeBytes,
      }),
    });
    return { ok: true, data: target };
  } catch (error) {
    return failure(error);
  }
}

/** Step 3: tells the API the file is in S3. The API then reads and parses it (a few seconds). */
export async function finishResumeUpload(
  resumeId: string,
): Promise<ActionResult<ResumeDetail>> {
  try {
    const resume = await apiFetch<ResumeDetail>(
      `/resumes/${resumeId}/complete`,
      { method: "POST" },
    );
    // The page shows the new resume the next time it renders.
    revalidatePath("/resumes");
    return { ok: true, data: resume };
  } catch (error) {
    return failure(error);
  }
}

/** The rename form's Server Action (same pattern as the application forms). */
export async function renameResume(
  id: string,
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  const name = formData.get("name");
  try {
    await apiFetch(`/resumes/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    });
  } catch (error) {
    return formStateFrom(error);
  }
  revalidatePath("/resumes");
  return {};
}

/** Deletes the resume, then shows the newest one left. Returns only if it failed. */
export async function deleteResume(
  id: string,
): Promise<{ ok: false; message: string }> {
  try {
    await apiFetch(`/resumes/${id}`, { method: "DELETE" });
  } catch (error) {
    return failure(error);
  }
  revalidatePath("/resumes");
  // Without ?id=, because that resume no longer exists.
  redirect("/resumes");
}

/** API errors become a message for the user; anything else is a real bug, so re-throw it. */
function failure(error: unknown): { ok: false; message: string } {
  if (!(error instanceof ApiError)) {
    throw error;
  }
  return { ok: false, message: error.message };
}
