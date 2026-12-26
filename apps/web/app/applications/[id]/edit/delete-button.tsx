"use client";

import { useState, useTransition } from "react";

import { deleteApplication } from "@/app/applications/actions";
import { secondaryButton } from "@/components/styles";

export function DeleteButton({ id }: { id: string }) {
  const [confirming, setConfirming] = useState(false);
  const [isPending, startTransition] = useTransition();

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className="self-start text-sm font-medium text-red-ink hover:underline"
      >
        Delete application
      </button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-3 text-sm">
      <span>Delete this application for good?</span>
      <button
        type="button"
        disabled={isPending}
        onClick={() => startTransition(() => deleteApplication(id))}
        className="rounded-full bg-red-ink px-4 py-2 font-medium text-on-brand disabled:opacity-50"
      >
        {isPending ? "Deleting…" : "Yes, delete"}
      </button>
      <button
        type="button"
        disabled={isPending}
        // Keyboard users land here first, so a second Enter doesn't delete anything.
        autoFocus
        onClick={() => setConfirming(false)}
        className={secondaryButton}
      >
        Cancel
      </button>
    </div>
  );
}
