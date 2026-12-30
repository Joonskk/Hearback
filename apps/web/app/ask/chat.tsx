"use client";

import { type KeyboardEvent, useState, useTransition } from "react";

import { askAgent } from "@/app/ask/actions";
import { Answer } from "@/app/ask/answer";
import { Question } from "@/app/ask/question";
import { ErrorBox } from "@/components/error-box";
import { card, primaryButton, textLink } from "@/components/styles";
import type { AgentResponse } from "@/lib/agent";
import { localTimeZone } from "@/lib/applications";
import { EXAMPLE_QUESTIONS, MAX_QUESTION_LENGTH } from "@/lib/ask";

type Turn = { question: string; response: AgentResponse };

export function Chat({
  initialQuestion = "",
}: {
  initialQuestion: string | undefined;
}) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState(initialQuestion);
  // The question being answered right now, to show it while the user waits.
  const [asked, setAsked] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function ask() {
    const question = text.trim();
    if (isPending || question === "") {
      return;
    }
    setAsked(question);
    setText("");
    setMessage(null);
    startTransition(async () => {
      const result = await askAgent(
        question,
        turns.at(-1)?.response.conversation_id,
        localTimeZone(),
      );
      if ("message" in result) {
        setMessage(result.message);
        setText(question); // back in the box, to try again
      } else {
        setTurns((current) => [
          ...current,
          { question, response: result.data },
        ]);
      }
    });
  }

  function startOver() {
    setTurns([]);
    setMessage(null);
  }

  const isEmpty = turns.length === 0 && !isPending;

  return (
    <div className="flex flex-col gap-6">
      {turns.map((turn, index) => (
        <div key={index} className="flex flex-col gap-6">
          <Question text={turn.question} />
          <Answer response={turn.response} />
        </div>
      ))}
      {isPending && (
        <div ref={scrollIntoView} className="flex flex-col gap-6">
          <Question text={asked} />
          <p role="status" className={`${card} animate-pulse text-muted`}>
            Looking through your applications, notes and resumes…
          </p>
        </div>
      )}

      <form
        // The browser checks "required" before this runs.
        onSubmit={(event) => {
          event.preventDefault();
          ask();
        }}
        className="flex flex-col gap-3"
      >
        <div className="flex items-end gap-2 rounded-2xl border bg-card p-2 shadow-sm focus-within:border-brand">
          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={submitOnEnter}
            required
            maxLength={MAX_QUESTION_LENGTH}
            rows={2}
            aria-label="Your question"
            placeholder={
              isEmpty ? "Ask about your job search" : "Ask a follow-up"
            }
            className="min-w-0 flex-1 resize-none bg-transparent px-3 py-2 outline-none placeholder:text-muted"
          />
          <button
            type="submit"
            disabled={isPending || text.trim() === ""}
            // With the question already filled in, pressing Enter asks it.
            autoFocus={initialQuestion !== ""}
            className={primaryButton}
          >
            Ask
          </button>
        </div>
        <ErrorBox message={message} />
      </form>

      {isEmpty ? (
        <ul className="flex flex-wrap gap-2 text-sm">
          {EXAMPLE_QUESTIONS.map((question) => (
            <li key={question}>
              <button
                type="button"
                onClick={() => setText(question)}
                className="rounded-full border bg-card px-3.5 py-1.5 text-left text-muted hover:text-foreground"
              >
                {question}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <button
          type="button"
          onClick={startOver}
          disabled={isPending}
          className={`self-start text-sm disabled:opacity-50 ${textLink}`}
        >
          New chat
        </button>
      )}
    </div>
  );
}

/** React calls this when the element appears: a new question moves to the top of the screen. */
function scrollIntoView(element: HTMLElement | null) {
  element?.scrollIntoView();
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
