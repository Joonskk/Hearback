"use client";

export default function ResumesError({ retry }: { retry: () => void }) {
  return (
    <main className="mx-auto flex max-w-3xl flex-col items-start gap-4 p-8">
      <p>Couldn&apos;t load your resumes. Is the API running?</p>
      <button type="button" onClick={retry} className="underline">
        Try again
      </button>
    </main>
  );
}
