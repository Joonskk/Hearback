"use server";

import { revalidatePath } from "next/cache";

import type { AgentResponse, StatusProposalBlock } from "@/lib/agent";
import { apiFetch } from "@/lib/api";
import { ApiError } from "@/lib/api-error";

/** What came back: the data, or a message to show the user. */
export type Result<T> = { data: T } | { message: string };

async function resultOf<T>(request: Promise<T>): Promise<Result<T>> {
  try {
    return { data: await request };
  } catch (error) {
    if (!(error instanceof ApiError)) {
      throw error; // a real bug: let error.tsx show it
    }
    // The daily limit (429) and Claude being down (503) come with a message for the user.
    return { message: error.message };
  }
}

/** Asks the agent. conversationId continues a chat; leave it out to start a new one. */
export async function askAgent(
  question: string,
  conversationId: string | undefined,
  timeZone: string,
): Promise<Result<AgentResponse>> {
  return resultOf(
    apiFetch<AgentResponse>("/agent", {
      method: "POST",
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
        time_zone: timeZone,
      }),
    }),
  );
}

export async function decideProposal(
  id: string,
  decision: "approve" | "dismiss",
): Promise<Result<StatusProposalBlock>> {
  const result = await resultOf(
    apiFetch<StatusProposalBlock>(`/agent/proposals/${id}/${decision}`, {
      method: "POST",
    }),
  );
  revalidatePath("/applications");
  return result;
}
