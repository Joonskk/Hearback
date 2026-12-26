import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { getApplication } from "@/app/applications/[id]/get-application";
import { History } from "@/app/applications/[id]/history";
import { JobDescription } from "@/app/applications/[id]/job-description";
import { StatusChanger } from "@/app/applications/[id]/status-changer";
import { BackLink } from "@/components/back-link";
import { CompanyTile } from "@/components/company-tile";
import { PageSkeleton } from "@/components/page-skeleton";
import { card, secondaryButton } from "@/components/styles";
import { formatDate, jobSourceLabel } from "@/lib/applications";
import { toHref } from "@/lib/resumes";

export const metadata: Metadata = { title: "Application" };

export default function ApplicationPage({
  params,
}: PageProps<"/applications/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <BackLink href="/applications" label="Applications" />
      <Suspense fallback={<PageSkeleton />}>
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
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex min-w-0 items-start gap-4">
          <CompanyTile name={application.company_name} large />
          <div className="min-w-0 wrap-break-word">
            <h1 className="text-4xl">{application.company_name}</h1>
            <p className="mt-1 text-lg text-muted">{application.title}</p>
            <p className="mt-1 text-sm text-muted">
              Applied {formatDate(application.applied_at)}
              {application.source !== "manual" &&
                ` · ${jobSourceLabel(application.source)}`}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Link
            href={`/applications/${application.id}/edit`}
            className={secondaryButton}
          >
            Edit
          </Link>
          {application.url !== null && (
            <a
              href={toHref(application.url)}
              target="_blank"
              rel="noreferrer"
              className={secondaryButton}
            >
              Open posting
            </a>
          )}
        </div>
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-[5fr_3fr]">
        <div className="flex min-w-0 flex-col gap-6">
          <section className={card}>
            <h2 className="mb-2 text-2xl">Notes</h2>
            {application.notes === null ? (
              <p className="text-muted">No notes yet. Add some with Edit.</p>
            ) : (
              <p className="wrap-break-word whitespace-pre-wrap">
                {application.notes}
              </p>
            )}
          </section>
          <section className={card}>
            <h2 className="mb-2 text-2xl">Job description</h2>
            {application.description === null ? (
              <p className="text-muted">
                No job description was saved with this application.
              </p>
            ) : (
              <JobDescription text={application.description} />
            )}
          </section>
        </div>
        <div className="flex min-w-0 flex-col gap-6">
          <StatusChanger id={application.id} status={application.status} />
          <History events={application.events} />
        </div>
      </div>
    </>
  );
}
