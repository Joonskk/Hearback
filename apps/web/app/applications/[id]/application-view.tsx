import type { ReactNode } from "react";

import { History } from "@/app/applications/[id]/history";
import { JobDescription } from "@/app/applications/[id]/job-description";
import { CompanyTile } from "@/components/company-tile";
import { card, secondaryButton } from "@/components/styles";
import {
  type ApplicationDetail,
  formatDate,
  jobSourceLabel,
} from "@/lib/applications";
import { toHref } from "@/lib/resumes";

/** One application. The parts that can change it are passed in, so the demo can leave them out. */
export function ApplicationView({
  application,
  editButton,
  statusCard,
}: {
  application: ApplicationDetail;
  editButton?: ReactNode;
  statusCard: ReactNode;
}) {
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
              {application.location !== null && ` · ${application.location}`}
              {application.source !== "manual" &&
                ` · ${jobSourceLabel(application.source)}`}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          {editButton}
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
              <p className="text-muted">No notes yet.</p>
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
          {statusCard}
          <History events={application.events} />
        </div>
      </div>
    </>
  );
}
