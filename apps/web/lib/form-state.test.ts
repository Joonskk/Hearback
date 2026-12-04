import { expect, test } from "vitest";

import { ApiError } from "@/lib/api-error";
import { fieldErrorsFrom, formStateFrom } from "@/lib/form-state";

test("fieldErrorsFrom maps each FastAPI detail to its field", () => {
  const details = [
    {
      loc: ["body", "company_name"],
      msg: "String should have at least 1 character",
    },
    {
      loc: ["body", "url"],
      msg: "String should have at most 2000 characters",
    },
  ];
  expect(fieldErrorsFrom(details)).toEqual({
    company_name: "String should have at least 1 character",
    url: "String should have at most 2000 characters",
  });
});

test("fieldErrorsFrom ignores details it can't read", () => {
  expect(fieldErrorsFrom(undefined)).toEqual({});
  expect(fieldErrorsFrom([{ loc: ["body"] }, "oops"])).toEqual({});
});

test("formStateFrom shows a 409 as a form message", () => {
  const error = new ApiError(
    409,
    "duplicate_application",
    "You already logged this job",
  );
  expect(formStateFrom(error)).toEqual({
    message: "You already logged this job",
  });
});

test("formStateFrom puts 422 errors under their fields", () => {
  const error = new ApiError(
    422,
    "invalid_input",
    "Some fields are missing or invalid",
    [{ loc: ["body", "title"], msg: "Field required" }],
  );
  expect(formStateFrom(error)).toEqual({
    message: "Please fix the fields below.",
    fieldErrors: { title: "Field required" },
  });
});

test("formStateFrom re-throws errors that aren't from the API", () => {
  const error = new Error("network down");
  expect(() => formStateFrom(error)).toThrow("network down");
});
