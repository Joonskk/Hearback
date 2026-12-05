import { expect, test } from "vitest";

import type { ApplicationEvent } from "@/lib/applications";
import { describeEvent } from "@/lib/events";

function makeEvent(fields: Partial<ApplicationEvent>): ApplicationEvent {
  return {
    id: "1",
    type: "created",
    from_status: null,
    to_status: "applied",
    source: "manual",
    occurred_at: "2026-12-01T00:00:00Z",
    details: {},
    ...fields,
  };
}

test("describeEvent for each event type", () => {
  expect(describeEvent(makeEvent({ type: "created" }))).toBe(
    "Logged the application",
  );
  expect(
    describeEvent(
      makeEvent({
        type: "status_changed",
        from_status: "applied",
        to_status: "interview",
      }),
    ),
  ).toBe("Applied → Interview");
  expect(describeEvent(makeEvent({ type: "note", to_status: null }))).toBe(
    "Updated notes",
  );
});

test("describeEvent falls back to the raw type", () => {
  expect(describeEvent(makeEvent({ type: "email_received" }))).toBe(
    "email_received",
  );
});
