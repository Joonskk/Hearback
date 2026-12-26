"use client";

import { useState, useTransition } from "react";

import { deleteResume } from "@/app/resumes/actions";
import { ErrorBox } from "@/components/error-box";
import { secondaryButton } from "@/components/styles";

export function DeleteButton({ id, name }: { id: string; name: string }) {
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className="text-sm font-medium text-red-ink hover:underline"
      >
        Delete resume
      </button>
    );
  }

  function confirmDelete() {
    setError(null);
    startTransition(async () => {
      // On success the action redirects, so a result here always means it failed.
      const result = await deleteResume(id);
      setError(result.message);
    });
  }

  return (
    <div className="flex flex-col gap-3 text-sm">
      <p className="wrap-break-word">
        Delete &ldquo;{name}&rdquo; for good? Ask won&apos;t use it anymore.
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={isPending}
          onClick={confirmDelete}
          className="rounded-full bg-red-ink px-4 py-2 font-medium text-on-brand disabled:opacity-50"
        >
          {isPending ? "Deleting…" : "Yes, delete"}
        </button>
        <button
          type="button"
          disabled={isPending}
          // Keyboard users land here first, so a second Enter doesn't delete anything.
          autoFocus
          onClick={() => {
            setConfirming(false);
            setError(null);
          }}
          className={secondaryButton}
        >
          Cancel
        </button>
      </div>
      {error !== null && <ErrorBox message={error} />}
    </div>
  );
}
