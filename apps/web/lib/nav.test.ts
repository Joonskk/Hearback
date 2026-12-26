import { expect, test } from "vitest";

import {
  DEMO_NAV_LINKS,
  firstName,
  initials,
  isActive,
  isDemo,
} from "@/lib/nav";

test("a link is active on its own page and the pages under it", () => {
  expect(isActive("/applications", "/applications")).toBe(true);
  expect(isActive("/applications", "/applications/123/edit")).toBe(true);
  expect(isActive("/applications", "/resumes")).toBe(false);
});

test("a link is not active on a page that only starts with the same letters", () => {
  expect(isActive("/ask", "/asking")).toBe(false);
});

test("Home is active only on the home page", () => {
  expect(isActive("/", "/")).toBe(true);
  expect(isActive("/", "/applications")).toBe(false);
});

test("the demo's Home is active only on the demo's home page", () => {
  expect(isActive("/demo", "/demo")).toBe(true);
  expect(isActive("/demo", "/demo/ask")).toBe(false);
});

test("every demo link stays inside the demo", () => {
  expect(DEMO_NAV_LINKS.map((link) => link.href)).toEqual([
    "/demo",
    "/demo/applications",
    "/demo/ask",
    "/demo/resumes",
  ]);
  expect(isDemo("/demo/ask")).toBe(true);
  expect(isDemo("/demonstration")).toBe(false);
  expect(isDemo("/ask")).toBe(false);
});

test("initials uses the first and last name", () => {
  expect(initials("Alex Rivera", "alex@example.com")).toBe("AR");
  expect(initials("alex sam rivera", "alex@example.com")).toBe("AR");
  expect(initials("Alex", "alex@example.com")).toBe("A");
});

test("initials falls back to the email", () => {
  expect(initials(null, "sam@example.com")).toBe("S");
  expect(initials(undefined, "sam@example.com")).toBe("S");
  expect(initials("  ", "sam@example.com")).toBe("S");
});

test("firstName is the first word, or undefined without a name", () => {
  expect(firstName("Alex Rivera")).toBe("Alex");
  expect(firstName(" ")).toBeUndefined();
  expect(firstName(null)).toBeUndefined();
});
