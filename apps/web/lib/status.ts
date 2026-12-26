export const STATUSES = [
  "applied",
  "assessment",
  "interview",
  "offer",
  "rejected",
  "stale",
] as const;

export type Status = (typeof STATUSES)[number];

export function statusLabel(status: Status): string {
  return status.charAt(0).toUpperCase() + status.slice(1);
}

/** Tailwind classes for each status badge (design doc 6.4). */
export const STATUS_COLORS: Record<Status, string> = {
  applied: "bg-gray text-gray-ink",
  assessment: "bg-gray text-gray-ink",
  interview: "bg-green text-green-ink",
  offer: "bg-green text-green-ink",
  rejected: "bg-red text-red-ink",
  stale: "bg-yellow text-yellow-ink",
};

/** The small dot next to a status name. */
export const STATUS_DOTS: Record<Status, string> = {
  applied: "bg-gray-ink",
  assessment: "bg-gray-ink",
  interview: "bg-green-ink",
  offer: "bg-green-ink",
  rejected: "bg-red-ink",
  stale: "bg-yellow-ink",
};

/** Turns a ?status= value from the URL into a Status, or undefined if it isn't one. */
export function parseStatus(value: unknown): Status | undefined {
  return STATUSES.find((status) => status === value);
}

/**
 * Normal next moves you can make by hand (mirrors ALLOWED in the API's state_machine.py).
 * "stale" is left out: only the system marks an application stale.
 */
export const NEXT_STATUSES: Record<Status, Status[]> = {
  applied: ["assessment", "interview", "offer", "rejected"],
  assessment: ["interview", "offer", "rejected"],
  interview: ["offer", "rejected"],
  offer: [],
  rejected: [],
  stale: ["assessment", "interview", "offer", "rejected"],
};

/** Every other status you could move to by hand to fix a mistake (the API flags these as corrections). */
export function correctionStatuses(current: Status): Status[] {
  return STATUSES.filter(
    (status) =>
      status !== current &&
      status !== "stale" &&
      !NEXT_STATUSES[current].includes(status),
  );
}
