import Link from "next/link";
import type { ReactNode } from "react";

import { ParsedProfile } from "@/app/resumes/parsed-profile";
import { DocumentTile } from "@/components/document-tile";
import { ErrorBox } from "@/components/error-box";
import { LocalDate } from "@/components/local-date";
import { card } from "@/components/styles";
import { formatDate } from "@/lib/applications";
import {
  PARSE_STATUS_COLORS,
  PARSE_STATUS_LABELS,
  type ParseStatus,
  type Resume,
  type ResumeDetail,
} from "@/lib/resumes";

/** One resume. The parts that can change it are passed in, so the demo can leave them out. */
export function SelectedResume({
  resume,
  renameForm,
  deleteButton,
}: {
  resume: ResumeDetail;
  renameForm?: ReactNode;
  deleteButton?: ReactNode;
}) {
  return (
    <section className={`${card} flex min-w-0 flex-col gap-6 sm:p-8`}>
      <div className="flex flex-col gap-3">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0 wrap-break-word">
            <h2 className="text-2xl">{resume.name}</h2>
            <p className="mt-1 text-sm text-muted">{resume.filename}</p>
          </div>
          <ParseStatusBadge status={resume.parse_status} />
        </div>
        {renameForm}
      </div>

      {resume.parse_status === "failed" && (
        <ErrorBox message={resume.parse_error} />
      )}
      {resume.parse_status === "pending" && (
        <p className="text-muted">
          We&apos;re still reading this resume. Refresh in a moment.
        </p>
      )}
      {resume.parsed_profile !== null && (
        <ParsedProfile profile={resume.parsed_profile} />
      )}

      {deleteButton !== undefined && (
        <div className="border-t pt-6">{deleteButton}</div>
      )}
    </section>
  );
}

/** Links to each resume. base is "/demo" in the demo. */
export function ResumePicker({
  resumes,
  selectedId,
  base = "",
}: {
  resumes: Resume[];
  selectedId: string;
  base?: string;
}) {
  return (
    <nav aria-label="Your resumes">
      <ul className="flex flex-col gap-2">
        {resumes.map((resume) => {
          const selected = resume.id === selectedId;
          return (
            <li key={resume.id}>
              <Link
                href={`${base}/resumes?id=${resume.id}`}
                aria-current={selected ? "page" : undefined}
                className={`flex items-center gap-3 rounded-2xl border p-3 ${
                  selected ? "border-brand bg-soft" : "bg-card hover:bg-panel"
                }`}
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
                {/* "Parsed" is the normal case, so only the others get a badge here. */}
                {resume.parse_status !== "parsed" && (
                  <ParseStatusBadge status={resume.parse_status} />
                )}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function ParseStatusBadge({ status }: { status: ParseStatus }) {
  return (
    <span
      className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${PARSE_STATUS_COLORS[status]}`}
    >
      {PARSE_STATUS_LABELS[status]}
    </span>
  );
}
