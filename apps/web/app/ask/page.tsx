import Link from "next/link";

import { AskForm } from "@/app/ask/ask-form";

export default function AskPage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 p-8">
      <Link href="/" className="text-sm underline">
        ← Home
      </Link>
      <div>
        <h1 className="text-2xl font-semibold">Ask</h1>
        <p className="text-sm text-zinc-500">
          Answers come only from your saved postings, application notes and
          resumes, with sources.
        </p>
      </div>
      <AskForm />
    </main>
  );
}
