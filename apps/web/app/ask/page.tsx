import type { Metadata } from "next";
import { Suspense } from "react";

import { Chat } from "@/app/ask/chat";
import { parseQuestion } from "@/lib/ask";

export const metadata: Metadata = { title: "Ask" };

export default function AskPage({ searchParams }: PageProps<"/ask">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-10">
      <div>
        <h1 className="text-4xl">Ask Hearback</h1>
        <p className="mt-2 text-muted">
          Ask about your job search, or say what changed, like “I got an
          interview at Stripe”. Answers come only from what you saved.
        </p>
      </div>
      <Suspense>
        <PrefilledChat searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

/** Fills in the question from /ask?q=..., but never asks it: every answer costs money. */
async function PrefilledChat({
  searchParams,
}: {
  searchParams: PageProps<"/ask">["searchParams"];
}) {
  const question = parseQuestion((await searchParams).q);
  // key: a different question in the URL gets a fresh chat.
  return <Chat key={question} initialQuestion={question} />;
}
