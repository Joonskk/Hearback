"use server";

import { revalidatePath } from "next/cache";

import { apiFetch } from "@/lib/api";
import { type FormState, formStateFrom } from "@/lib/form-state";
import { profileFromForm } from "@/lib/profile";

export async function saveProfile(
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  try {
    await apiFetch("/profile", {
      method: "PUT",
      body: JSON.stringify(profileFromForm(formData)),
    });
  } catch (error) {
    return formStateFrom(error);
  }
  revalidatePath("/settings");
  return { saved: true };
}
