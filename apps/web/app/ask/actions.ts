"use server";

import { apiFetch } from "@/lib/api";
import type { AskResponse } from "@/lib/ask";
import { ApiError } from "@/lib/api-error";

/** What the Ask form shows: the last question and either its answer or an error. */
export type AskState = {
  question?: string;
  response?: AskResponse;
  message?: string;
};

export async function askQuestion(
  _previous: AskState,
  formData: FormData,
): Promise<AskState> {
  const question = String(formData.get("question") ?? "");
  try {
    const response = await apiFetch<AskResponse>("/ask", {
      method: "POST",
      body: JSON.stringify({ question }),
    });
    return { question, response };
  } catch (error) {
    if (!(error instanceof ApiError)) {
      throw error; // a real bug: let error.tsx show it
    }
    if (error.status === 422) {
      return { question, message: "Type a question of up to 500 characters." };
    }
    // The daily limit (429) and Claude being down (503) come with a message for the user.
    return { question, message: error.message };
  }
}
