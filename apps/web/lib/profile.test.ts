import { expect, test } from "vitest";

import { profileFromForm, yesNo } from "@/lib/profile";

function form(answers: Record<string, string>): FormData {
  const formData = new FormData();
  for (const [name, value] of Object.entries(answers)) {
    formData.set(name, value);
  }
  return formData;
}

test("profileFromForm reads every answer", () => {
  const answers = {
    work_authorized: "yes",
    needs_sponsorship: "no",
    citizenship: "neither",
    visa_status: "f1_cpt",
  };
  expect(profileFromForm(form(answers))).toEqual({
    work_authorized: true,
    needs_sponsorship: false,
    citizenship: "neither",
    visa_status: "f1_cpt",
  });
});

test("profileFromForm turns an empty answer into null, not no", () => {
  const answers = {
    work_authorized: "",
    needs_sponsorship: "",
    citizenship: "",
    visa_status: "",
  };
  expect(profileFromForm(form(answers))).toEqual({
    work_authorized: null,
    needs_sponsorship: null,
    citizenship: null,
    visa_status: null,
  });
});

test("profileFromForm clears the visa status when its question isn't shown", () => {
  const answers = {
    work_authorized: "yes",
    needs_sponsorship: "no",
    citizenship: "citizen",
  };
  expect(profileFromForm(form(answers))).toEqual({
    work_authorized: true,
    needs_sponsorship: false,
    citizenship: "citizen",
    visa_status: null,
  });
});

test("yesNo picks the saved answer in the menu", () => {
  expect(yesNo(true)).toBe("yes");
  expect(yesNo(false)).toBe("no");
  expect(yesNo(null)).toBe("");
});
