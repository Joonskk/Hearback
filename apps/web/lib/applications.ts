import type { Status } from "@/lib/status";

/** One row of GET /applications (mirrors ApplicationOut in the API). */
export type Application = {
  id: string;
  status: Status;
  company_name: string;
  title: string;
  url: string | null;
  source: string;
  applied_at: string;
  last_event_at: string;
  location: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
};

/** One entry in an application's history (mirrors EventOut in the API). */
export type ApplicationEvent = {
  id: string;
  type: string; // "created" | "status_changed" | "note"
  from_status: Status | null;
  to_status: Status | null;
  source: string;
  occurred_at: string;
  details: { correction?: boolean; note?: string; notes?: string | null };
};

/** GET /applications/{id}: the application plus its history, newest first. */
export type ApplicationDetail = Application & {
  // Application & { ... } means "everything in Application, plus these fields".
  description: string | null;
  events: ApplicationEvent[];
};

/** Mirrors ApplicationPage in the API. */
export type ApplicationPage = {
  items: Application[];
  next_cursor: string | null;
};

/** GET /applications/counts: how many applications are in each status. */
export type StatusCounts = Record<Status, number>;

export function totalCount(counts: StatusCounts): number {
  return Object.values(counts).reduce((sum, count) => sum + count, 0);
}

/** Which applications to show (mirrors ApplicationFilters in the API). */
export type ApplicationFilters = {
  status?: Status | null;
  company?: string | null;
  location?: string | null;
  mentions?: string | null;
  applied_from?: string | null;
  applied_to?: string | null;
  quiet_for_days?: number | null;
};

/** The query string of GET /applications (mirrors ApplicationQuery in the API). */
export type ApplicationQuery = ApplicationFilters & {
  oldest_first?: boolean;
  cursor?: string;
};

/** Builds "/applications?status=...&cursor=..." leaving out empty values. */
export function applicationsPath(filters: ApplicationQuery = {}): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null) {
      params.set(name, String(value));
    }
  }
  const query = params.toString();
  return query === "" ? "/applications" : `/applications?${query}`;
}

/**
 * "2026-09-01T00:00:00Z" → "Sep 1, 2026".
 *
 * The default is right for "Applied on", which is a day saved as midnight UTC. For the
 * moment something happened, use <LocalDate>, which shows the user's own day.
 */
export function formatDate(iso: string, timeZone = "UTC"): string {
  return new Date(iso).toLocaleDateString("en-US", {
    dateStyle: "medium",
    timeZone,
  });
}

/** The browser's time zone, like "America/Los_Angeles". */
export function localTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}

/** Today in the browser's time zone, the way <input type="date"> writes it: "2026-12-29". */
export function localToday(now = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${month}-${day}`;
}

/** Where a posting came from (mirrors JobSource in the API). */
export const JOB_SOURCES = [
  "manual",
  "greenhouse",
  "lever",
  "ashby",
  "workday",
  "other",
] as const;

/** "greenhouse" → "Greenhouse". */
export function jobSourceLabel(source: string): string {
  return source.charAt(0).toUpperCase() + source.slice(1);
}

/** "2026-09-01T12:00:00Z" → "2026-09-01", the format <input type="date"> uses. */
export function toDateInput(iso: string): string {
  return new Date(iso).toISOString().slice(0, 10);
}

/** "2026-09-01" → "2026-09-01T00:00:00Z" (midnight UTC, matching formatDate). */
export function fromDateInput(value: string): string {
  return `${value}T00:00:00Z`;
}
