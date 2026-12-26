/** One source under an answer (mirrors AskSource in the API). */
export type AskSource = {
  number: number;
  chunk_id: string;
  source_type: "job_posting" | "resume" | "application_note";
  source_id: string;
  title: string;
  section: string | null;
  content: string;
  score: number;
};

/** POST /ask (mirrors AskResponse). */
export type AskResponse = {
  answer: string;
  found: boolean;
  sources: AskSource[];
};

/** Same limit as the API (AskRequest). */
export const MAX_QUESTION_LENGTH = 500;

export const EXAMPLE_QUESTIONS = [
  "Which jobs I applied to use Python?",
  "What do my notes say about recruiter calls?",
  "Which of my projects used a database?",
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

const SOURCE_TYPE_LABELS: Record<AskSource["source_type"], string> = {
  job_posting: "Job posting",
  resume: "Resume",
  application_note: "Your notes",
};

/** What a source card shows: "NovaPay", then "Job posting · Backend Engineer Intern". */
export function describeSource(source: AskSource): {
  heading: string;
  detail: string;
} {
  // Titles look like "NovaPay · Backend Engineer Intern", "Resume · SWE resume"
  // and "Notes · NovaPay · Backend Engineer Intern".
  const parts = source.title.split(" · ");
  if (source.source_type !== "job_posting") {
    parts.shift(); // the label below already says "Resume" or "Your notes"
  }
  const [heading, ...rest] = parts;
  const detail = [SOURCE_TYPE_LABELS[source.source_type], ...rest];
  if (source.section !== null) {
    detail.push(source.section);
  }
  return { heading, detail: detail.join(" · ") };
}
