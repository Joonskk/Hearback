"use client";

import Link from "next/link";
import { useState, useTransition } from "react";

import { loadMoreApplications } from "@/app/applications/actions";
import { StatusBadge } from "@/app/applications/status-badge";
import { CompanyTile } from "@/components/company-tile";
import { secondaryButton } from "@/components/styles";
import { type Application, formatDate } from "@/lib/applications";
import type { Status } from "@/lib/status";

type Props = {
  initialItems: Application[];
  initialCursor: string | null;
  status: Status | undefined;
  /** Goes in front of every link. "/demo" in the demo. */
  base?: string;
};

export function ApplicationRows({
  initialItems,
  initialCursor,
  status,
  base = "",
}: Props) {
  const [items, setItems] = useState(initialItems);
  const [cursor, setCursor] = useState(initialCursor);
  const [shownPage, setShownPage] = useState(initialItems);

  // After an add, edit or delete, the server sends a fresh first page.
  // useState ignores new props, so reset the rows ourselves when that happens.
  if (initialItems !== shownPage) {
    setShownPage(initialItems);
    setItems(initialItems);
    setCursor(initialCursor);
  }
  const [isPending, startTransition] = useTransition();

  function loadMore() {
    if (cursor === null) {
      return;
    }
    startTransition(async () => {
      const page = await loadMoreApplications(status, cursor);
      setItems((current) => [...current, ...page.items]);
      setCursor(page.next_cursor);
    });
  }

  return (
    <>
      <ul className="divide-y overflow-hidden rounded-2xl border bg-card">
        {items.map((application) => (
          <li key={application.id}>
            <ApplicationRow application={application} base={base} />
          </li>
        ))}
      </ul>
      {cursor !== null && (
        <button
          type="button"
          onClick={loadMore}
          disabled={isPending}
          className={`${secondaryButton} cursor-pointer self-center`}
        >
          {isPending ? "Loading…" : "Load more"}
        </button>
      )}
    </>
  );
}

function ApplicationRow({
  application,
  base,
}: {
  application: Application;
  base: string;
}) {
  const appliedOn = `Applied ${formatDate(application.applied_at)}`;

  return (
    <Link
      href={`${base}/applications/${application.id}`}
      className="flex items-center gap-3 px-4 py-3.5 -outline-offset-2 hover:bg-panel sm:gap-4 sm:px-6"
    >
      <CompanyTile name={application.company_name} />
      {/* min-w-0 lets a long title wrap instead of pushing the status off a phone screen. */}
      <div className="min-w-0 flex-1">
        <p className="font-medium wrap-break-word">
          {application.company_name}
        </p>
        <p className="text-sm wrap-break-word text-muted">
          {application.title}
          {application.location !== null && ` · ${application.location}`}
        </p>
        <p className="mt-0.5 text-xs text-muted sm:hidden">{appliedOn}</p>
      </div>
      <p className="hidden w-40 text-sm text-muted sm:block">{appliedOn}</p>
      <div className="flex shrink-0 justify-end sm:w-24">
        <StatusBadge status={application.status} />
      </div>
    </Link>
  );
}
