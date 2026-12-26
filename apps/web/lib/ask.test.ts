import { expect, test } from "vitest";

import {
  askPath,
  type AskSource,
  MAX_QUESTION_LENGTH,
  parseQuestion,
  sourceLabel,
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

test("sourceLabel names the kind of document, its title and section", () => {
  expect(sourceLabel(source)).toBe(
    "Posting · NovaPay · Backend Engineer Intern · Requirements",
  );
});

test("sourceLabel leaves out a missing section", () => {
  expect(
    sourceLabel({ ...source, source_type: "application_note", section: null }),
  ).toBe("Your notes · NovaPay · Backend Engineer Intern");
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
