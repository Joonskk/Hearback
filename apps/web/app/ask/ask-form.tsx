"use client";

import { useActionState } from "react";

import { type AskState, askQuestion } from "@/app/ask/actions";
import { FieldError } from "@/app/applications/field-error";
import {
  type AskResponse,
  MAX_QUESTION_LENGTH,
  sourceLabel,
  splitCitations,
} from "@/lib/ask";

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

  return (
    <div className="flex flex-col gap-6">
      <form action={formAction} className="flex flex-col gap-2">
        <textarea
          name="question"
          defaultValue={state.question}
          required
          maxLength={MAX_QUESTION_LENGTH}
          rows={3}
          placeholder="Which of my jobs are remote? What did the NovaPay recruiter say?"
          className="rounded border px-3 py-2"
        />
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={isPending}
            // With the question already filled in, pressing Enter asks it.
            autoFocus={initialQuestion !== undefined}
            className="rounded-full bg-brand px-4 py-1 text-on-brand disabled:opacity-50"
          >
            {isPending ? "Thinking…" : "Ask"}
          </button>
          <FieldError message={state.message} />
        </div>
      </form>
      {state.response !== undefined && <Answer response={state.response} />}
    </div>
  );
}

function Answer({ response }: { response: AskResponse }) {
  return (
    <section className="flex flex-col gap-4">
      {/* pre-wrap keeps Claude's line breaks and "- " list items. */}
      <p className="whitespace-pre-wrap leading-relaxed">
        {splitCitations(response.answer).map((piece, index) =>
          piece.kind === "text" ? (
            piece.text
          ) : (
            <sup key={index}>
              <a href={`#source-${piece.number}`} className="text-soft-ink">
                [{piece.number}]
              </a>
            </sup>
          ),
        )}
      </p>
      {response.sources.length > 0 && (
        <ol className="flex flex-col gap-2 text-sm">
          {response.sources.map((source) => (
            <li
              key={source.chunk_id}
              id={`source-${source.number}`}
              className="rounded border p-3"
            >
              <details>
                <summary className="cursor-pointer">
                  [{source.number}] {sourceLabel(source)}
                </summary>
                <p className="mt-2 whitespace-pre-wrap text-muted">
                  {source.content}
                </p>
              </details>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
