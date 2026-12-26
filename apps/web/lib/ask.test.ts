import { expect, test } from "vitest";

import {
  answerBlocks,
  askPath,
  type AskSource,
  describeSource,
  MAX_QUESTION_LENGTH,
  parseQuestion,
  splitCitations,
} from "@/lib/ask";

test("splitCitations separates text and markers in order", () => {
  expect(splitCitations("Uses Kafka.[1][2] Remote.[2]")).toEqual([
    { kind: "text", text: "Uses Kafka." },
    { kind: "citation", number: 1 },
    { kind: "citation", number: 2 },
    { kind: "text", text: " Remote." },
    { kind: "citation", number: 2 },
  ]);
});

test("splitCitations keeps text without markers as one piece", () => {
  expect(splitCitations("I couldn't find that.")).toEqual([
    { kind: "text", text: "I couldn't find that." },
  ]);
});

test("splitCitations handles multi-digit numbers", () => {
  expect(splitCitations("A[12]")).toEqual([
    { kind: "text", text: "A" },
    { kind: "citation", number: 12 },
  ]);
});

test("splitCitations of an empty answer is empty", () => {
  expect(splitCitations("")).toEqual([]);
});

const source: AskSource = {
  number: 1,
  chunk_id: "c1",
  source_type: "job_posting",
  source_id: "p1",
  title: "NovaPay · Backend Engineer Intern",
  section: "Requirements",
  content: "Python or Go",
  score: 0.9,
};

test("describeSource shows the company first, then the kind of document", () => {
  expect(describeSource(source)).toEqual({
    heading: "NovaPay",
    detail: "Job posting · Backend Engineer Intern · Requirements",
  });
});

test("describeSource doesn't repeat the kind that starts a title", () => {
  expect(
    describeSource({
      ...source,
      source_type: "resume",
      title: "Resume · SWE resume",
      section: "Experience",
    }),
  ).toEqual({ heading: "SWE resume", detail: "Resume · Experience" });
  expect(
    describeSource({
      ...source,
      source_type: "application_note",
      title: "Notes · NovaPay · Backend Engineer Intern",
      section: null,
    }),
  ).toEqual({
    heading: "NovaPay",
    detail: "Your notes · Backend Engineer Intern",
  });
});

test("answerBlocks separates paragraphs and lists", () => {
  expect(
    answerBlocks("Two jobs:\n- NovaPay[1]\n- Quill AI[2]\n\nBoth are remote."),
  ).toEqual([
    { kind: "paragraph", lines: ["Two jobs:"] },
    { kind: "list", lines: ["NovaPay[1]", "Quill AI[2]"] },
    { kind: "paragraph", lines: ["Both are remote."] },
  ]);
});

test("answerBlocks keeps a marker with the line it follows", () => {
  expect(answerBlocks("- NovaPay\n[1][2]- Quill AI\n[3]")).toEqual([
    { kind: "list", lines: ["NovaPay[1][2]", "Quill AI[3]"] },
  ]);
});

test("a question survives the trip through the URL", () => {
  const question = "Which jobs use C++ & Kafka?";
  const url = new URL(askPath(question), "https://example.com");
  expect(url.pathname).toBe("/ask");
  expect(parseQuestion(url.searchParams.get("q"))).toBe(question);
});

test("parseQuestion ignores missing, blank and repeated values", () => {
  expect(parseQuestion(undefined)).toBeUndefined();
  expect(parseQuestion("  ")).toBeUndefined();
  expect(parseQuestion(["a", "b"])).toBeUndefined();
});

test("parseQuestion cuts a question that is too long", () => {
  expect(parseQuestion("a".repeat(600))).toHaveLength(MAX_QUESTION_LENGTH);
});
