"use client";

import { type KeyboardEvent, useActionState, useRef, useState } from "react";

import { type AskState, askQuestion } from "@/app/ask/actions";
import { Answer } from "@/app/ask/answer";
import { ErrorBox } from "@/components/error-box";
import { card, primaryButton } from "@/components/styles";
import { EXAMPLE_QUESTIONS, MAX_QUESTION_LENGTH } from "@/lib/ask";

export function AskForm({
  initialQuestion,
}: {
  initialQuestion: string | undefined;
}) {
  const initialState: AskState = { question: initialQuestion };
  const [state, formAction, isPending] = useActionState(
    askQuestion,
    initialState,
  );
  // The question being answered right now, to show it while the user waits.
  const [asked, setAsked] = useState("");
  const questionBox = useRef<HTMLTextAreaElement>(null);

  function submit(formData: FormData) {
    setAsked(String(formData.get("question") ?? ""));
    formAction(formData);
  }

  /** Puts an example in the box without asking it, so the user can still change it. */
  function fillIn(question: string) {
    if (questionBox.current !== null) {
      questionBox.current.value = question;
      questionBox.current.focus();
    }
  }

  const answered = state.response !== undefined;

  return (
    <div className="flex flex-col gap-6">
      {isPending && (
        <>
          <Question text={asked} />
          <p role="status" className={`${card} animate-pulse text-muted`}>
            Searching your postings, notes and resumes…
          </p>
        </>
      )}
      {!isPending && state.response !== undefined && (
        <>
          <Question text={state.question ?? ""} />
          <Answer response={state.response} />
        </>
      )}

      <form action={submit} className="flex flex-col gap-3">
        <div className="flex items-end gap-2 rounded-2xl border bg-card p-2 shadow-sm focus-within:border-brand">
          <textarea
            ref={questionBox}
            name="question"
            // After an answer the box is empty; after an error the question is still there.
            defaultValue={answered ? "" : state.question}
            required
            maxLength={MAX_QUESTION_LENGTH}
            rows={2}
            aria-label="Your question"
            placeholder={
              answered ? "Ask another question" : "Ask about your job search"
            }
            onKeyDown={submitOnEnter}
            className="min-w-0 flex-1 resize-none bg-transparent px-3 py-2 outline-none placeholder:text-muted"
          />
          <button
            type="submit"
            disabled={isPending}
            // With the question already filled in, pressing Enter asks it.
            autoFocus={initialQuestion !== undefined}
            className={primaryButton}
          >
            Ask
          </button>
        </div>
        <ErrorBox message={isPending ? null : state.message} />
      </form>

      <ul className="flex flex-wrap gap-2 text-sm">
        {EXAMPLE_QUESTIONS.map((question) => (
          <li key={question}>
            <button
              type="button"
              onClick={() => fillIn(question)}
              className="rounded-full border bg-card px-3.5 py-1.5 text-left text-muted hover:text-foreground"
            >
              {question}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Enter asks, Shift+Enter starts a new line. */
function submitOnEnter(event: KeyboardEvent<HTMLTextAreaElement>) {
  // While typing Korean, Japanese or Chinese, Enter only finishes the current character.
  if (
    event.key !== "Enter" ||
    event.shiftKey ||
    event.nativeEvent.isComposing
  ) {
    return;
  }
  event.preventDefault();
  event.currentTarget.form?.requestSubmit();
}

function Question({ text }: { text: string }) {
  return (
    <p className="max-w-[85%] self-end rounded-2xl rounded-br-sm bg-brand px-4 py-3 font-medium wrap-break-word whitespace-pre-wrap text-on-brand">
      {text}
    </p>
  );
}
