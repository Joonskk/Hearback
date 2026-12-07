/** One row of GET /resumes (mirrors ResumeOut in the API). */
export type Resume = {
  id: string;
  name: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  parse_status: ParseStatus;
  parse_error: string | null;
  uploaded_at: string | null;
  created_at: string;
};

export type ParseStatus = "pending" | "parsed" | "failed";

/** GET /resumes/{id} and POST /resumes/{id}/complete (mirrors ResumeDetail). */
export type ResumeDetail = Resume & {
  parsed_profile: ResumeProfile | null;
};

/** POST /resumes/upload-url (mirrors ResumeUploadUrl). */
export type UploadTarget = {
  resume_id: string;
  upload_url: string;
  expires_in: number;
};

// The parsed profile (mirrors ResumeProfile and its item classes in app/schemas.py).
export type ResumeProfile = {
  is_resume: boolean;
  header: ResumeHeader;
  education: EducationItem[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  activities: ActivityItem[];
  awards: AwardItem[];
  skills: string[];
  certifications: string[];
};

export type ResumeHeader = {
  name: string | null;
  name_prefix: string | null;
  name_suffix: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  linkedin_url: string | null;
  github_url: string | null;
  portfolio_url: string | null;
  other_urls: string[];
};

/** The date fields that education, experience, projects and activities share. */
export type DateRange = {
  start_month: number | null;
  start_year: number | null;
  end_month: number | null;
  end_year: number | null;
  is_current?: boolean; // education has no "currently" checkbox
};

export type EducationItem = DateRange & {
  school: string;
  degree: string | null;
  major: string | null;
  gpa: string | null;
  coursework: string[];
};

export type ExperienceItem = DateRange & {
  title: string;
  company: string;
  location: string | null;
  is_current: boolean;
  bullets: string[];
};

export type ProjectItem = DateRange & {
  name: string;
  link: string | null;
  is_current: boolean;
  bullets: string[];
};

export type ActivityItem = DateRange & {
  role: string;
  organization: string;
  location: string | null;
  is_current: boolean;
  bullets: string[];
};

export type AwardItem = {
  title: string;
  issuer: string | null;
  month: number | null;
  year: number | null;
  description: string | null;
};

/** Same limit as the API (MAX_RESUME_BYTES): 5 MB. */
export const MAX_RESUME_BYTES = 5 * 1024 * 1024;

/**
 * Checks a file before uploading it. Returns an error message, or null if it's fine.
 * The API checks again; this just saves the user a slow upload that would fail.
 */
export function checkResumeFile(file: {
  type: string;
  size: number;
}): string | null {
  if (file.type !== "application/pdf") {
    return "Only PDF files are supported. Export your resume as a PDF and try again.";
  }
  if (file.size === 0) {
    return "This file is empty.";
  }
  if (file.size > MAX_RESUME_BYTES) {
    return "This file is larger than 5 MB.";
  }
  return null;
}

/** Same limit as the API (ResumeName): 100 characters. */
export const MAX_RESUME_NAME_LENGTH = 100;

/**
 * Checks a resume name before uploading. Returns an error message, or null if it's fine.
 * Like the API, it ignores spaces around the name and upper/lower case.
 */
export function checkResumeName(
  name: string,
  existingNames: string[],
): string | null {
  const trimmed = name.trim();
  if (trimmed === "") {
    return 'Give this resume a name, e.g. "SWE resume".';
  }
  if (trimmed.length > MAX_RESUME_NAME_LENGTH) {
    return "Names can be at most 100 characters.";
  }
  const taken = existingNames.some(
    (existing) => existing.toLowerCase() === trimmed.toLowerCase(),
  );
  if (taken) {
    return `You already have a resume named "${trimmed}".`;
  }
  return null;
}

/** "SWE Resume.pdf" → "SWE Resume": a starting point for the name box. */
export function nameFromFilename(filename: string): string {
  return filename.replace(/\.pdf$/i, "");
}

const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

/** (7, 2026) → "Jul 2026", (null, 2026) → "2026", (null, null) → null. */
export function formatMonthYear(
  month: number | null,
  year: number | null,
): string | null {
  if (year === null) {
    return null;
  }
  if (month === null) {
    return `${year}`;
  }
  return `${MONTHS[month - 1]} ${year}`;
}

/** "Aug 2026 – May 2028", "May 2025 – Present", or just one side if the other is missing. */
export function formatDateRange(range: DateRange): string {
  const start = formatMonthYear(range.start_month, range.start_year);
  const end =
    range.is_current === true
      ? "Present"
      : formatMonthYear(range.end_month, range.end_year);
  if (start !== null && end !== null) {
    return `${start} – ${end}`;
  }
  return start ?? end ?? "";
}

/**
 * Resumes write links without "https://" ("github.com/jane"); a browser would treat
 * that as a page on our own site. Anything that isn't http(s) gets "https://" in front,
 * which also turns a "javascript:..." link from the parsed text into a harmless one.
 */
export function toHref(url: string): string {
  if (url.startsWith("https://") || url.startsWith("http://")) {
    return url;
  }
  return `https://${url}`;
}

export const PARSE_STATUS_LABELS: Record<ParseStatus, string> = {
  pending: "Reading…",
  parsed: "Parsed",
  failed: "Failed",
};

export const PARSE_STATUS_COLORS: Record<ParseStatus, string> = {
  pending: "bg-zinc-100 text-zinc-700",
  parsed: "bg-green-100 text-green-800",
  failed: "bg-red-100 text-red-800",
};
