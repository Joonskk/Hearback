/** GET and PUT /profile (mirrors UserProfileFields in the API). null means not answered. */
export type UserProfile = {
  work_authorized: boolean | null;
  needs_sponsorship: boolean | null;
  citizenship: string | null;
  visa_status: string | null;
};

/** The values the API accepts, and what the menus show for them. */
export const CITIZENSHIPS = [
  { value: "citizen", label: "Yes" },
  {
    value: "permanent_resident",
    label: "No, I'm a permanent resident (green card)",
  },
  { value: "neither", label: "No, neither" },
];

export const VISA_STATUSES = [
  { value: "f1", label: "F-1" },
  { value: "f1_cpt", label: "F-1 with CPT" },
  { value: "f1_opt", label: "F-1 with OPT" },
  { value: "f1_stem_opt", label: "F-1 with STEM OPT" },
  { value: "j1", label: "J-1" },
  { value: "j1_academic_training", label: "J-1 with Academic Training" },
  { value: "h1b", label: "H-1B" },
  { value: "h4", label: "H-4" },
  { value: "h4_ead", label: "H-4 with EAD" },
  { value: "l1", label: "L-1" },
  { value: "l2", label: "L-2" },
  { value: "e3", label: "E-3" },
  { value: "tn", label: "TN" },
  { value: "o1", label: "O-1" },
  { value: "green_card_pending", label: "Green card application pending" },
  { value: "refugee_or_asylee", label: "Refugee or asylee" },
  { value: "asylum_pending", label: "Asylum pending" },
  { value: "tps", label: "TPS" },
  { value: "daca", label: "DACA" },
  { value: "other", label: "Other" },
];

/** Reads the settings form. An empty answer, or a question that wasn't shown, becomes null. */
export function profileFromForm(formData: FormData): UserProfile {
  return {
    work_authorized: yesNoAnswer(formData, "work_authorized"),
    needs_sponsorship: yesNoAnswer(formData, "needs_sponsorship"),
    citizenship: answer(formData, "citizenship"),
    visa_status: answer(formData, "visa_status"),
  };
}

function answer(formData: FormData, name: string): string | null {
  const value = formData.get(name);
  return typeof value === "string" && value !== "" ? value : null;
}

function yesNoAnswer(formData: FormData, name: string): boolean | null {
  const value = answer(formData, name);
  return value === null ? null : value === "yes";
}

/** true → "yes", false → "no", null → "": the values of the yes/no buttons. */
export function yesNo(value: boolean | null): string {
  if (value === null) {
    return "";
  }
  return value ? "yes" : "no";
}
