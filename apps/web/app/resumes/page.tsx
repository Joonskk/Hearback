import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { DeleteButton } from "@/app/resumes/delete-button";
import { ParsedProfile } from "@/app/resumes/parsed-profile";
import { RenameForm } from "@/app/resumes/rename-form";
import { ResumeUploader } from "@/app/resumes/resume-uploader";
import { DocumentTile } from "@/components/document-tile";
import { ErrorBox } from "@/components/error-box";
import { PageSkeleton } from "@/components/page-skeleton";
import { card } from "@/components/styles";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/applications";
import {
  PARSE_STATUS_COLORS,
  PARSE_STATUS_LABELS,
  type ParseStatus,
  type Resume,
  type ResumeDetail,
} from "@/lib/resumes";

export const metadata: Metadata = { title: "Resumes" };

export default function ResumesPage({ searchParams }: PageProps<"/resumes">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <h1 className="text-4xl">Resumes</h1>
      <Suspense fallback={<PageSkeleton />}>
        <Resumes searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function Resumes({
  searchParams,
}: {
  searchParams: PageProps<"/resumes">["searchParams"];
}) {
  // Each upload is its own resume with its own parsed profile. Newest first.
  const resumes = await apiFetch<Resume[]>("/resumes");
  // The uploader needs the names in use, to stop a duplicate before uploading.
  const uploader = (
    <ResumeUploader existingNames={resumes.map((resume) => resume.name)} />
  );
  if (resumes.length === 0) {
    return (
      <div className="flex max-w-xl flex-col gap-4">
        <p className="text-muted">
          Upload a PDF, and Hearback turns it into a profile with your
          experience, projects and skills. Then you can ask about it.
        </p>
        {uploader}
      </div>
    );
  }

  // ?id=... picks a resume; otherwise show the newest.
  const { id } = await searchParams;
  const selectedId = typeof id === "string" ? id : resumes[0].id;
  const resume = await apiFetch<ResumeDetail>(`/resumes/${selectedId}`);

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[1fr_2fr]">
      <div className="flex min-w-0 flex-col gap-4">
        {uploader}
        <ResumePicker resumes={resumes} selectedId={resume.id} />
      </div>
      <SelectedResume resume={resume} />
    </div>
  );
}

function SelectedResume({ resume }: { resume: ResumeDetail }) {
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
        {/* key: a fresh, closed form after a rename or when you pick another resume. */}
        <RenameForm
          key={`${resume.id} ${resume.name}`}
          id={resume.id}
          name={resume.name}
        />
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

      <div className="border-t pt-6">
        <DeleteButton key={resume.id} id={resume.id} name={resume.name} />
      </div>
    </section>
  );
}

function ResumePicker({
  resumes,
  selectedId,
}: {
  resumes: Resume[];
  selectedId: string;
}) {
  return (
    <nav aria-label="Your resumes">
      <ul className="flex flex-col gap-2">
        {resumes.map((resume) => {
          const selected = resume.id === selectedId;
          return (
            <li key={resume.id}>
              <Link
                href={`/resumes?id=${resume.id}`}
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
                      Uploaded {formatDate(resume.uploaded_at)}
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
