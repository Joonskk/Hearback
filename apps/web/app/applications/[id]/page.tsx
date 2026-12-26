import Link from "next/link";
import { Suspense } from "react";

import { getApplication } from "@/app/applications/[id]/get-application";
import { StatusChanger } from "@/app/applications/[id]/status-changer";
import { StatusBadge } from "@/app/applications/status-badge";
import { type ApplicationDetail, formatDate } from "@/lib/applications";
import { describeEvent } from "@/lib/events";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Application" };

export default function ApplicationPage({
  params,
}: PageProps<"/applications/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-6 p-8">
      <Link href="/applications" className="text-sm underline">
        ← Back to applications
      </Link>
      <Suspense fallback={<p>Loading…</p>}>
        <ApplicationDetails params={params} />
      </Suspense>
    </main>
  );
}

async function ApplicationDetails({
  params,
}: {
  params: PageProps<"/applications/[id]">["params"];
}) {
  const { id } = await params;
  const application = await getApplication(id);

  return (
    <>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl">{application.company_name}</h1>
          <p className="text-muted">{application.title}</p>
        </div>
        <StatusBadge status={application.status} />
      </div>

      <dl className="grid grid-cols-[max-content_1fr] gap-x-6 gap-y-2 text-sm">
        <dt className="text-muted">Applied</dt>
        <dd>{formatDate(application.applied_at)}</dd>
        <dt className="text-muted">Source</dt>
        <dd>{application.source}</dd>
        <dt className="text-muted">Posting</dt>
        <dd>
          {application.url === null ? (
            "—"
          ) : (
            <a href={application.url} className="break-all underline">
              {application.url}
            </a>
          )}
        </dd>
        <dt className="text-muted">Notes</dt>
        <dd className="whitespace-pre-wrap">{application.notes ?? "—"}</dd>
      </dl>

      {application.description !== null && (
        <details className="rounded border p-4 text-sm">
          <summary className="cursor-pointer font-medium">
            Job description
          </summary>
          <p className="mt-3 whitespace-pre-wrap text-muted">
            {application.description}
          </p>
        </details>
      )}

      <Link
        href={`/applications/${application.id}/edit`}
        className="self-start text-sm underline"
      >
        Edit notes and date, or delete
      </Link>

      <StatusChanger id={application.id} status={application.status} />

      <History application={application} />
    </>
  );
}

function History({ application }: { application: ApplicationDetail }) {
  return (
    <section className="flex flex-col gap-3">
      <h2 className="font-medium">History</h2>
      <ol className="flex flex-col gap-3 border-l pl-4">
        {application.events.map((event) => (
          <li key={event.id} className="text-sm">
            <p>
              {describeEvent(event)}
              {event.details.correction === true && (
                <span className="ml-2 rounded bg-yellow px-1.5 py-0.5 text-xs text-yellow-ink">
                  correction
                </span>
              )}
            </p>
            {event.details.note !== undefined && (
              <p className="text-muted">“{event.details.note}”</p>
            )}
            <p className="text-xs text-muted">
              {formatDate(event.occurred_at)} · {event.source}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
