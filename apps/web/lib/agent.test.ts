import { expect, test } from "vitest";

import { describeStep } from "@/lib/agent";

test("describeStep names the filters, not how the list is shown", () => {
  expect(
    describeStep({
      tool: "list_applications",
      arguments: {
        mentions: "Python",
        applied_from: "2026-12-01",
        company: null,
        show_to_user: true,
        limit: 5,
      },
    }),
  ).toBe(
    "Checked your applications (mentions: Python, applied from: 2026-12-01)",
  );
  expect(describeStep({ tool: "list_applications", arguments: {} })).toBe(
    "Checked your applications",
  );
});

test("describeStep shows what was searched", () => {
  expect(
    describeStep({
      tool: "search_knowledge",
      arguments: { query: "visa sponsorship" },
    }),
  ).toBe("Searched for “visa sponsorship”");
});

test("describeStep doesn't break on a tool it doesn't know", () => {
  expect(describeStep({ tool: "list_contacts", arguments: {} })).toBe(
    "list_contacts",
  );
});
