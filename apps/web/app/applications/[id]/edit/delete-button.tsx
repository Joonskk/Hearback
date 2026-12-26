"use client";

import { useState, useTransition } from "react";

import { deleteApplication } from "@/app/applications/actions";

export function DeleteButton({ id }: { id: string }) {
  const [confirming, setConfirming] = useState(false);
  const [isPending, startTransition] = useTransition();

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className="self-start text-sm text-red-ink underline"
      >
        Delete application
      </button>
    );
  }

  return (
    <div className="flex items-center gap-3 text-sm">
      <span>Delete this application for good?</span>
      <button
        type="button"
        disabled={isPending}
        onClick={() => startTransition(() => deleteApplication(id))}
        className="rounded-full bg-red-ink px-3 py-1 text-on-brand disabled:opacity-50"
      >
        {isPending ? "Deleting…" : "Yes, delete"}
      </button>
      <button
        type="button"
        disabled={isPending}
        onClick={() => setConfirming(false)}
        className="underline"
      >
        Cancel
      </button>
    </div>
  );
}
