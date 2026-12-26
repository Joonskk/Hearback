import { AskForm } from "@/app/ask/ask-form";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Ask" };

export default function AskPage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 p-8">
      <div>
        <h1 className="text-3xl">Ask</h1>
        <p className="text-sm text-muted">
          Answers come only from your saved postings, application notes and
          resumes, with sources.
        </p>
      </div>
      <AskForm />
    </main>
  );
}
