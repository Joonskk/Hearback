import { expect, test } from "vitest";

import {
  checkResumeFile,
  checkResumeName,
  formatDateRange,
  formatMonthYear,
  MAX_RESUME_BYTES,
  nameFromFilename,
  toHref,
} from "@/lib/resumes";

test("checkResumeFile accepts a PDF under 5 MB", () => {
  expect(checkResumeFile({ type: "application/pdf", size: 120_000 })).toBe(
    null,
  );
});

test("checkResumeFile rejects other file types", () => {
  expect(checkResumeFile({ type: "image/png", size: 120_000 })).toBe(
    "Only PDF files are supported. Export your resume as a PDF and try again.",
  );
});

test("checkResumeFile rejects an empty file", () => {
  expect(checkResumeFile({ type: "application/pdf", size: 0 })).toBe(
    "This file is empty.",
  );
});

test("checkResumeFile rejects a file over 5 MB", () => {
  expect(
    checkResumeFile({ type: "application/pdf", size: MAX_RESUME_BYTES + 1 }),
  ).toBe("This file is larger than 5 MB.");
});

test("formatMonthYear with and without a month", () => {
  expect(formatMonthYear(7, 2026)).toBe("Jul 2026");
  expect(formatMonthYear(null, 2026)).toBe("2026");
  expect(formatMonthYear(null, null)).toBe(null);
});

test("formatDateRange with both ends", () => {
  expect(
    formatDateRange({
      start_month: 8,
      start_year: 2026,
      end_month: 5,
      end_year: 2028,
    }),
  ).toBe("Aug 2026 – May 2028");
});

test("formatDateRange for something current", () => {
  expect(
    formatDateRange({
      start_month: 5,
      start_year: 2025,
      end_month: null,
      end_year: null,
      is_current: true,
    }),
  ).toBe("May 2025 – Present");
});

test("formatDateRange with only a graduation date", () => {
  expect(
    formatDateRange({
      start_month: null,
      start_year: null,
      end_month: 5,
      end_year: 2026,
    }),
  ).toBe("May 2026");
});

test("formatDateRange with no dates", () => {
  expect(
    formatDateRange({
      start_month: null,
      start_year: null,
      end_month: null,
      end_year: null,
    }),
  ).toBe("");
});

test("toHref adds https:// when missing", () => {
  expect(toHref("github.com/jane")).toBe("https://github.com/jane");
  expect(toHref("https://jane.dev")).toBe("https://jane.dev");
});

test("toHref makes a javascript: link harmless", () => {
  expect(toHref("javascript:alert(1)")).toBe("https://javascript:alert(1)");
});

test("checkResumeName accepts a new name", () => {
  expect(checkResumeName("Data resume", ["SWE resume"])).toBe(null);
});

test("checkResumeName rejects a name in use, ignoring case and spaces", () => {
  expect(checkResumeName("  swe RESUME ", ["SWE resume"])).toBe(
    'You already have a resume named "swe RESUME".',
  );
});

test("checkResumeName rejects an empty name", () => {
  expect(checkResumeName("   ", [])).toBe(
    'Give this resume a name, e.g. "SWE resume".',
  );
});

test("checkResumeName rejects a name over 100 characters", () => {
  expect(checkResumeName("x".repeat(101), [])).toBe(
    "Names can be at most 100 characters.",
  );
});

test("nameFromFilename drops the .pdf", () => {
  expect(nameFromFilename("SWE Resume.PDF")).toBe("SWE Resume");
  expect(nameFromFilename("resume")).toBe("resume");
});
