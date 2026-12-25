import { expect, test } from "vitest";

import { type AskSource, sourceLabel, splitCitations } from "@/lib/ask";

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
