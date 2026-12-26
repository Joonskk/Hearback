import { expect, test } from "vitest";

import { tileColor } from "@/lib/company";

test("a company always gets the same color, whatever the capitals", () => {
  expect(tileColor("NovaPay")).toBe(tileColor("novapay"));
});

test("different companies can get different colors", () => {
  expect(tileColor("NovaPay")).not.toBe(tileColor("Tidewater"));
});

test("an empty name still gets a color", () => {
  expect(tileColor("")).toMatch(/^bg-/);
});
