import { expect, test } from "vitest";

import {
  companyLogo,
  companySite,
  onlineLogoUrl,
  tileColor,
} from "@/lib/company";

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

test("a company's site is usually its name plus .com", () => {
  expect(companySite("ASML")).toBe("asml.com");
  expect(companySite(" Two Sigma ")).toBe("twosigma.com");
  expect(companySite("NovaPay, Inc.")).toBe("novapay.com");
});

test("some companies have another site", () => {
  expect(companySite("Semgrep")).toBe("semgrep.dev");
  expect(companySite("Character.ai")).toBe("character.ai");
});

test("a name without letters we can use has no site", () => {
  expect(companySite("  ")).toBeUndefined();
  expect(companySite("삼성전자")).toBeUndefined();
});

test("the online logo is looked up by site", () => {
  const url = new URL(onlineLogoUrl("Two Sigma", "pk_test") ?? "");
  expect(url.pathname).toBe("/twosigma.com");
  expect(url.searchParams.get("token")).toBe("pk_test");
  expect(url.searchParams.get("fallback")).toBe("404");
});

test("a name can't change the rest of the address", () => {
  const url = new URL(onlineLogoUrl("A/B?token=x", "pk_test") ?? "");
  expect(url.pathname).toBe("/abtokenx.com");
  expect(url.searchParams.get("token")).toBe("pk_test");
});

test("there is no online logo without a key", () => {
  expect(onlineLogoUrl("ASML", undefined)).toBeUndefined();
  expect(onlineLogoUrl("ASML", "")).toBeUndefined();
});
