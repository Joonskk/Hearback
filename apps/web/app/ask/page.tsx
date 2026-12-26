import type { Metadata } from "next";
import { Suspense } from "react";

import { AskForm } from "@/app/ask/ask-form";
import { parseQuestion } from "@/lib/ask";

export const metadata: Metadata = { title: "Ask" };

export default function AskPage({ searchParams }: PageProps<"/ask">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-10">
      <div>
        <h1 className="text-4xl">Ask</h1>
        <p className="mt-2 text-muted">
          Answers come only from your saved postings, notes and resumes, and
          show their sources.
        </p>
      </div>
      <Suspense>
        <PrefilledForm searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

/** Fills in the question from /ask?q=..., but never asks it: every answer costs money. */
async function PrefilledForm({
  searchParams,
}: {
  searchParams: PageProps<"/ask">["searchParams"];
}) {
  const question = parseQuestion((await searchParams).q);
  // key: a different question in the URL gets a fresh form.
  return <AskForm key={question} initialQuestion={question} />;
}
