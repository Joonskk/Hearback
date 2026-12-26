import { expect, test } from "vitest";

import { totalCount } from "@/lib/applications";
import { splitCitations } from "@/lib/ask";
import { DEMO_QUESTIONS, demoAnswer } from "@/lib/demo/answers";
import {
  demoApplication,
  demoApplications,
  demoCounts,
  demoRecent,
} from "@/lib/demo/applications";
import { DEMO_RESUMES } from "@/lib/demo/resumes";
import { STATUSES } from "@/lib/status";

test("the counts match the list, and every status has an example", () => {
  const counts = demoCounts();

  expect(totalCount(counts)).toBe(demoApplications().length);
  for (const status of STATUSES) {
    expect(counts[status]).toBeGreaterThan(0);
    expect(demoApplications(status)).toHaveLength(counts[status]);
  }
});

test("applications are sorted by applied date, recent ones by last change", () => {
  const applied = demoApplications().map((item) => item.applied_at);
  const changed = demoRecent(4).map((item) => item.last_event_at);

  expect(applied).toEqual([...applied].sort().reverse());
  expect(changed).toEqual([...changed].sort().reverse());
  expect(changed).toHaveLength(4);
});

test("an application's history starts and ends where it should", () => {
  for (const { events, status } of demoApplications()) {
    expect(events[0].to_status).toBe(status);
    expect(events[events.length - 1].type).toBe("created");
  }
});

test("unknown ids and questions have no sample", () => {
  expect(demoApplication("nope")).toBeUndefined();
  expect(demoAnswer("What is the meaning of life?")).toBeUndefined();
  expect(demoAnswer("constructor")).toBeUndefined();
});

test("every citation has a source, and every source is cited", () => {
  for (const question of DEMO_QUESTIONS) {
    const response = demoAnswer(question);
    const cited = splitCitations(response?.answer ?? "").flatMap((piece) =>
      piece.kind === "citation" ? [piece.number] : [],
    );
    const numbers = response?.sources.map((source) => source.number);
    expect([...new Set(cited)].sort()).toEqual(numbers);
  }
});

test("every source quotes the sample data word for word", () => {
  const sources = DEMO_QUESTIONS.flatMap(
    (question) => demoAnswer(question)?.sources ?? [],
  );

  for (const source of sources) {
    if (source.source_type === "resume") {
      const resume = DEMO_RESUMES.find((item) => item.id === source.source_id);
      const text = JSON.stringify(resume?.parsed_profile);
      for (const line of source.content.split("\n")) {
        expect(text).toContain(line.replace(/^- /, ""));
      }
    } else {
      const application = demoApplication(source.source_id);
      const text =
        source.source_type === "job_posting"
          ? application?.description
          : application?.notes;
      expect(text).toContain(source.content);
      expect(source.title).toContain(
        `${application?.company_name} · ${application?.title}`,
      );
    }
  }
});
