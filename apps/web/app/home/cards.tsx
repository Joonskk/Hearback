import Link from "next/link";

import { StatusBadge } from "@/app/applications/status-badge";
import { CompanyTile } from "@/components/company-tile";
import { DocumentTile } from "@/components/document-tile";
import { LocalDate } from "@/components/local-date";
import { card, secondaryButton, textLink } from "@/components/styles";
import {
  type Application,
  applicationsPath,
  type StatusCounts,
  totalCount,
} from "@/lib/applications";
import type { Resume } from "@/lib/resumes";
import { STATUS_DOTS, STATUSES, statusLabel } from "@/lib/status";

const rowLink =
  "-mx-2 flex items-center gap-3 rounded-xl px-2 py-2.5 hover:bg-panel";

// In these cards, base goes in front of every link. It is "/demo" in the demo.

export function StatusCard({
  counts,
  base = "",
}: {
  counts: StatusCounts;
  base?: string;
}) {
  const total = totalCount(counts);

  return (
    <section className={card}>
      <div className="mb-4 flex items-baseline justify-between gap-4">
        <h2 className="text-2xl">
          {total === 1 ? "1 application" : `${total} applications`}
        </h2>
        <Link href={`${base}/applications`} className={`text-sm ${textLink}`}>
          View all
        </Link>
      </div>
      <ul className="grid grid-cols-3 gap-2 lg:grid-cols-6">
        {STATUSES.map((status) => (
          <li key={status}>
            <Link
              href={`${base}${applicationsPath({ status })}`}
              className="block rounded-xl border border-transparent bg-panel p-3 hover:border-line"
            >
              <span className="flex items-center gap-1.5 text-xs text-muted sm:text-sm">
                <span
                  className={`size-2 shrink-0 rounded-full ${STATUS_DOTS[status]}`}
                />
                {statusLabel(status)}
              </span>
              <span className="mt-1 block font-serif text-3xl">
                {counts[status]}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function RecentCard({
  applications,
  base = "",
}: {
  applications: Application[];
  base?: string;
}) {
  return (
    <section className={card}>
      <h2 className="mb-2 text-2xl">Recently updated</h2>
      {applications.length === 0 ? (
        <>
          <p className="mb-4 text-muted">
            Add a job you applied to, and it shows up here.
          </p>
          <Link href="/applications/new" className={secondaryButton}>
            Add application
          </Link>
        </>
      ) : (
        <ul>
          {applications.map((application) => (
            <li key={application.id}>
              <Link
                href={`${base}/applications/${application.id}`}
                className={rowLink}
              >
                <CompanyTile name={application.company_name} />
                <span className="min-w-0 flex-1 wrap-break-word">
                  <span className="block font-medium">
                    {application.company_name}
                  </span>
                  <span className="block text-sm text-muted">
                    {application.title}
                  </span>
                </span>
                <StatusBadge status={application.status} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function ResumesCard({
  resumes,
  base = "",
}: {
  resumes: Resume[];
  base?: string;
}) {
  return (
    <section className={card}>
      <h2 className="mb-2 text-2xl">Resumes</h2>
      {resumes.length === 0 ? (
        <p className="text-muted">
          Upload a PDF, and Hearback turns it into a profile you can ask about.
        </p>
      ) : (
        <ul>
          {resumes.slice(0, 3).map((resume) => (
            <li key={resume.id}>
              <Link
                href={`${base}/resumes?id=${resume.id}`}
                className={rowLink}
              >
                <DocumentTile />
                <span className="min-w-0 flex-1 wrap-break-word">
                  <span className="block font-medium">{resume.name}</span>
                  {resume.uploaded_at !== null && (
                    <span className="block text-sm text-muted">
                      Uploaded <LocalDate iso={resume.uploaded_at} />
                    </span>
                  )}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <Link
        href={`${base}/resumes`}
        className={`${secondaryButton} mt-4 w-full`}
      >
        {resumes.length === 0 ? "Upload a resume" : "Manage resumes"}
      </Link>
    </section>
  );
}
