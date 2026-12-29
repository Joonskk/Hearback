import type { Metadata } from "next";
import { Suspense } from "react";

import { Answer } from "@/app/ask/answer";
import { Question } from "@/app/ask/question";
import { QuestionLinks } from "@/app/home/question-links";
import { parseQuestion } from "@/lib/ask";
import { DEMO_QUESTIONS, demoAnswer } from "@/lib/demo/answers";
import { DEMO } from "@/lib/nav";

export const metadata: Metadata = { title: "Ask" };

export default function DemoAskPage({ searchParams }: PageProps<"/demo/ask">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-10">
      <div>
        <h1 className="text-4xl">Ask Hearback</h1>
        <p className="mt-2 text-muted">
          Pick a question to see a saved answer. With an account, you can ask
          anything about your own job search, and follow up.
        </p>
      </div>
      <QuestionLinks questions={DEMO_QUESTIONS} base={DEMO} />
      <Suspense>
        <SavedAnswer searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function SavedAnswer({
  searchParams,
}: {
  searchParams: PageProps<"/demo/ask">["searchParams"];
}) {
  const question = parseQuestion((await searchParams).q);
  const response = question === undefined ? undefined : demoAnswer(question);
  if (question === undefined || response === undefined) {
    return null;
  }

  return (
    // key: a new question starts with its details closed again.
    <div key={question} className="flex flex-col gap-6">
      <Question text={question} />
      <Answer response={response} base={DEMO} />
    </div>
  );
}
