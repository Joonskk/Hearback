import type { Source } from "@/lib/agent";

/** Same limit as the API (AgentRequest). */
export const MAX_QUESTION_LENGTH = 500;

export const EXAMPLE_QUESTIONS = [
  "Show me every job that uses Python",
  "Which applications have had no news for a month?",
  "What do my notes say about recruiter calls?",
];

/** The Ask page with this question filled in: "/ask?q=Which+jobs..." */
export function askPath(question: string): string {
  return `/ask?${new URLSearchParams({ q: question })}`;
}

/** Turns a ?q= value from the URL into a question, or undefined if there isn't one. */
export function parseQuestion(value: unknown): string | undefined {
  if (typeof value !== "string" || value.trim() === "") {
    return undefined;
  }
  return value.trim().slice(0, MAX_QUESTION_LENGTH);
}

/** A piece of an answer: plain text, or a [n] marker that points at source n. */
export type AnswerPiece =
  { kind: "text"; text: string } | { kind: "citation"; number: number };

/** Splits "Uses Kafka.[1] Remote.[2]" into text and citation pieces, in order. */
export function splitCitations(answer: string): AnswerPiece[] {
  const pieces: AnswerPiece[] = [];
  let rest = 0; // where the text after the last marker starts
  for (const match of answer.matchAll(/\[(\d+)\]/g)) {
    if (match.index > rest) {
      pieces.push({ kind: "text", text: answer.slice(rest, match.index) });
    }
    pieces.push({ kind: "citation", number: Number(match[1]) });
    rest = match.index + match[0].length;
  }
  if (rest < answer.length) {
    pieces.push({ kind: "text", text: answer.slice(rest) });
  }
  return pieces;
}

/** A paragraph or a bullet list. Each item is one line, with its [n] markers. */
export type AnswerBlock = { kind: "paragraph" | "list"; lines: string[] };

/** Splits an answer into paragraphs and lists (lines that start with "- "). */
export function answerBlocks(answer: string): AnswerBlock[] {
  // A marker can land at the start of a line; it belongs to the line before.
  const lines = answer.replace(/(\n+)((?:\[\d+\])+)/g, "$2$1").split("\n");
  const blocks: AnswerBlock[] = [];
  let current: AnswerBlock | null = null; // null after a blank line

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (line === "") {
      current = null;
      continue;
    }
    const isItem = line.startsWith("- ");
    const kind = isItem ? "list" : "paragraph";
    if (current === null || current.kind !== kind) {
      current = { kind, lines: [] };
      blocks.push(current);
    }
    current.lines.push(isItem ? line.slice(2) : line);
  }
  return blocks;
}

const SOURCE_LABELS: Record<string, string> = {
  application: "Your application",
  applications: "Your applications",
  application_note: "Your notes",
  job_posting: "Job posting",
  resume: "Resume",
};

/** What a source card shows: "NovaPay", then "Job posting · Backend Engineer Intern". */
export function describeSource(source: Source): {
  heading: string;
  detail: string;
  isCompany: boolean;
} {
  const [kind] = source.source.split(":");
  // Titles look like "NovaPay · Backend Engineer Intern", "Resume · SWE resume"
  // and "Notes · NovaPay · Backend Engineer Intern".
  const parts = source.title.split(" · ");
  if (kind === "resume" || kind === "application_note") {
    parts.shift(); // the label below already says "Resume" or "Your notes"
  }
  const [heading, ...rest] = parts;
  return {
    heading,
    detail: [SOURCE_LABELS[kind] ?? kind, ...rest].join(" · "),
    isCompany: kind !== "resume" && kind !== "applications",
  };
}
