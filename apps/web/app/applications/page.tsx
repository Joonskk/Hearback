import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { ApplicationRows } from "@/app/applications/application-rows";
import { ListSkeleton } from "@/app/applications/list-skeleton";
import { card, primaryButton } from "@/components/styles";
import { apiFetch } from "@/lib/api";
import {
  applicationsPath,
  type ApplicationPage,
  type StatusCounts,
  totalCount,
} from "@/lib/applications";
import { parseStatus, type Status, STATUSES, statusLabel } from "@/lib/status";

export const metadata: Metadata = { title: "Applications" };

export default function ApplicationsPage({
  searchParams,
}: PageProps<"/applications">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-4xl">Applications</h1>
        <Link href="/applications/new" className={primaryButton}>
          Add application
        </Link>
      </div>
      <Suspense fallback={<ListSkeleton />}>
        <ApplicationList searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function ApplicationList({
  searchParams,
}: {
  searchParams: PageProps<"/applications">["searchParams"];
}) {
  const status = parseStatus((await searchParams).status);
  // Both requests start together, so the page waits for the slower one, not for the sum.
  const [page, counts] = await Promise.all([
    apiFetch<ApplicationPage>(applicationsPath(status)),
    apiFetch<StatusCounts>("/applications/counts"),
  ]);

  if (totalCount(counts) === 0) {
    return <NoApplications />;
  }

  return (
    <>
      <StatusFilter current={status} counts={counts} />
      {page.items.length === 0 ? (
        <p className={`${card} py-12 text-center text-muted`}>
          {status === undefined
            ? "No applications to show."
            : `No applications with status “${statusLabel(status)}”.`}
        </p>
      ) : (
        <ApplicationRows
          initialItems={page.items}
          initialCursor={page.next_cursor}
          status={status}
        />
      )}
    </>
  );
}

function NoApplications() {
  return (
    <div className={`${card} flex flex-col items-center py-16 text-center`}>
      <h2 className="text-2xl">No applications yet</h2>
      <p className="mt-2 mb-6 max-w-sm text-muted">
        Add a job you applied to, and Hearback keeps its status, notes and
        posting together.
      </p>
      <Link href="/applications/new" className={primaryButton}>
        Add your first application
      </Link>
    </div>
  );
}

function StatusFilter({
  current,
  counts,
}: {
  current: Status | undefined;
  counts: StatusCounts;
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
            href={applicationsPath(option.status)}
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
