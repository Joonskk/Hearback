import { expect, test } from "vitest";

import {
  answerBlocks,
  askPath,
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

test("describeSource shows the company first, then the kind of document", () => {
  expect(
    describeSource({
      source: "job_posting:p1",
      title: "NovaPay · Backend Engineer Intern · Requirements",
      text: "Python or Go",
    }),
  ).toEqual({
    heading: "NovaPay",
    detail: "Job posting · Backend Engineer Intern · Requirements",
    isCompany: true,
  });
});

test("describeSource doesn't repeat the kind that starts a title", () => {
  expect(
    describeSource({
      source: "resume:r1",
      title: "Resume · SWE resume · Experience",
      text: "",
    }),
  ).toEqual({
    heading: "SWE resume",
    detail: "Resume · Experience",
    isCompany: false,
  });
  expect(
    describeSource({
      source: "application_note:a1",
      title: "Notes · NovaPay · Backend Engineer Intern",
      text: "",
    }),
  ).toEqual({
    heading: "NovaPay",
    detail: "Your notes · Backend Engineer Intern",
    isCompany: true,
  });
});

test("describeSource of the totals isn't a company", () => {
  expect(
    describeSource({
      source: "applications:totals",
      title: "Application totals",
      text: "",
    }),
  ).toEqual({
    heading: "Application totals",
    detail: "Your applications",
    isCompany: false,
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
