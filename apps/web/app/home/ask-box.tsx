import Form from "next/form";

import { primaryButton } from "@/components/styles";
import { QuestionLinks } from "@/app/home/question-links";
import { EXAMPLE_QUESTIONS, MAX_QUESTION_LENGTH } from "@/lib/ask";

/** Opens the Ask page with the question filled in. Nothing is asked until you press Ask there. */
export function AskBox() {
  return (
    <div className="flex flex-col gap-3">
      <Form
        action="/ask"
        className="flex items-center gap-2 rounded-2xl border bg-card p-2 shadow-sm focus-within:border-brand"
      >
        <input
          name="q"
          required
          maxLength={MAX_QUESTION_LENGTH}
          aria-label="Your question"
          placeholder="Ask about your job search"
          className="min-w-0 flex-1 bg-transparent px-3 py-2 outline-none placeholder:text-muted"
        />
        <button type="submit" className={`${primaryButton} cursor-pointer`}>
          Ask
        </button>
      </Form>
      <QuestionLinks questions={EXAMPLE_QUESTIONS} />
    </div>
  );
}
