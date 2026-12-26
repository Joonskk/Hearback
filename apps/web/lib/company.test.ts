import { expect, test } from "vitest";

import { companyLogo, tileColor } from "@/lib/company";

test("a company always gets the same color, whatever the capitals", () => {
  expect(tileColor("NovaPay")).toBe(tileColor("novapay"));
});

test("different companies can get different colors", () => {
  expect(tileColor("NovaPay")).not.toBe(tileColor("Tidewater"));
});

test("an empty name still gets a color", () => {
  expect(tileColor("")).toMatch(/^bg-/);
});

test("known companies have a logo, whatever the capitals", () => {
  expect(companyLogo("nvidia")).toBe("/logos/nvidia.svg");
  expect(companyLogo("TikTok USDS JV")).toBe("/logos/tiktok.svg");
});

test("other companies have no logo", () => {
  expect(companyLogo("NovaPay")).toBeUndefined();
  expect(companyLogo("Metabase")).toBeUndefined();
});
