import Link from "next/link";

import { askPath } from "@/lib/ask";

/** Questions that open the Ask page. base is "/demo" in the demo. */
export function QuestionLinks({
  questions,
  base = "",
}: {
  questions: string[];
  base?: string;
}) {
  return (
    <ul className="flex flex-wrap gap-2 text-sm">
      {questions.map((question) => (
        <li key={question}>
          <Link
            href={`${base}${askPath(question)}`}
            className="block rounded-full border bg-card px-3.5 py-1.5 text-muted hover:text-foreground"
          >
            {question}
          </Link>
        </li>
      ))}
    </ul>
  );
}
