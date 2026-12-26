import { expect, test } from "vitest";

import {
  applicationsPath,
  formatDate,
  fromDateInput,
  jobSourceLabel,
  toDateInput,
  totalCount,
} from "@/lib/applications";

test("applicationsPath with no filters", () => {
  expect(applicationsPath()).toBe("/applications");
});

test("applicationsPath with status and cursor", () => {
  expect(applicationsPath("interview", "abc=")).toBe(
    "/applications?status=interview&cursor=abc%3D",
  );
});

test("formatDate shows the UTC date", () => {
  expect(formatDate("2026-09-01T23:30:00Z")).toBe("Sep 1, 2026");
});

test("toDateInput keeps only the UTC date", () => {
  expect(toDateInput("2026-09-01T23:30:00Z")).toBe("2026-09-01");
});

test("fromDateInput makes midnight UTC", () => {
  expect(fromDateInput("2026-09-01")).toBe("2026-09-01T00:00:00Z");
});

test("totalCount adds up every status", () => {
  const counts = {
    applied: 11,
    assessment: 3,
    interview: 4,
    offer: 1,
    rejected: 4,
    stale: 0,
  };
  expect(totalCount(counts)).toBe(23);
});

test("jobSourceLabel starts with a capital letter", () => {
  expect(jobSourceLabel("greenhouse")).toBe("Greenhouse");
});
