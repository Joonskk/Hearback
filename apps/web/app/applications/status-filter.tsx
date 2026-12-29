import Link from "next/link";

import {
  applicationsPath,
  type StatusCounts,
  totalCount,
} from "@/lib/applications";
import { type Status, STATUSES, statusLabel } from "@/lib/status";

/** One link per status. base is "/demo" in the demo. */
export function StatusFilter({
  current,
  counts,
  base = "",
}: {
  current: Status | undefined;
  counts: StatusCounts;
  base?: string;
}) {
  const options: {
    label: string;
    status: Status | undefined;
    count: number;
  }[] = [
    { label: "All", status: undefined, count: totalCount(counts) },
    ...STATUSES.map((status) => ({
      label: statusLabel(status),
      status,
      count: counts[status],
    })),
  ];

  return (
    <nav
      aria-label="Filter by status"
      className="flex flex-wrap gap-2 text-sm font-medium"
    >
      {options.map((option) => {
        const active = option.status === current;
        return (
          <Link
            key={option.label}
            href={`${base}${applicationsPath({ status: option.status })}`}
            aria-current={active ? "page" : undefined}
            className={`rounded-full border px-3.5 py-1.5 ${
              active
                ? "border-brand bg-brand text-on-brand"
                : "bg-card text-muted hover:text-foreground"
            }`}
          >
            {option.label} {option.count}
          </Link>
        );
      })}
    </nav>
  );
}
