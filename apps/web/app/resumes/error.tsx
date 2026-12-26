"use client";

import { secondaryButton } from "@/components/styles";

export default function ResumesError({ retry }: { retry: () => void }) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col items-start gap-4 px-4 py-10">
      <p>Couldn&apos;t load your resumes. Is the API running?</p>
      <button type="button" onClick={retry} className={secondaryButton}>
        Try again
      </button>
    </main>
  );
}
