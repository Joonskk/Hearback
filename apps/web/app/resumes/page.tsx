import Link from "next/link";
import { Suspense } from "react";

import { ParsedProfile } from "@/app/resumes/parsed-profile";
import { RenameForm } from "@/app/resumes/rename-form";
import { ResumeUploader } from "@/app/resumes/resume-uploader";
import { apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/applications";
import {
  PARSE_STATUS_COLORS,
  PARSE_STATUS_LABELS,
  type ParseStatus,
  type Resume,
  type ResumeDetail,
} from "@/lib/resumes";

export default function ResumesPage({ searchParams }: PageProps<"/resumes">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 p-8">
      <Link href="/" className="text-sm underline">
        ← Home
      </Link>
      <h1 className="text-2xl font-semibold">My resumes</h1>
      <Suspense fallback={<p>Loading…</p>}>
        <ResumeList searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function ResumeList({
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
      <>
        {uploader}
        <p className="text-zinc-500">
          No resumes yet. Upload a PDF and we&apos;ll turn it into a profile.
        </p>
      </>
    );
  }

  // ?id=... picks a resume; otherwise show the newest.
  const { id } = await searchParams;
  const selectedId = typeof id === "string" ? id : resumes[0].id;
  const resume = await apiFetch<ResumeDetail>(`/resumes/${selectedId}`);

  return (
    <>
      {uploader}
      <section className="flex flex-col gap-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-medium">{resume.name}</h2>
            <p className="text-sm text-zinc-500">
              {resume.filename}
              {resume.uploaded_at !== null &&
                ` · uploaded ${formatDate(resume.uploaded_at)}`}
            </p>
          </div>
          <ParseStatusBadge status={resume.parse_status} />
        </div>
        {/* key: a fresh form (and name box) when you switch to another resume. */}
        <RenameForm key={resume.id} id={resume.id} name={resume.name} />

        {resume.parse_status === "failed" && (
          <p className="rounded bg-red-50 p-3 text-sm text-red-800">
            {resume.parse_error}
          </p>
        )}
        {resume.parse_status === "pending" && (
          <p className="text-sm text-zinc-500">
            We&apos;re still reading this resume. Refresh in a moment.
          </p>
        )}
        {resume.parsed_profile !== null && (
          <ParsedProfile profile={resume.parsed_profile} />
        )}
      </section>

      <ResumePicker resumes={resumes} selectedId={resume.id} />
    </>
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
    <section className="flex flex-col gap-2">
      <h2 className="font-medium">All resumes</h2>
      <ul className="flex flex-col divide-y rounded border text-sm">
        {resumes.map((resume) => (
          <li key={resume.id}>
            <Link
              href={`/resumes?id=${resume.id}`}
              className={`flex items-center justify-between gap-4 px-4 py-2 ${
                resume.id === selectedId ? "bg-zinc-100" : ""
              }`}
            >
              <span>
                <span className="font-medium">{resume.name}</span>
                <span className="ml-2 text-zinc-500">{resume.filename}</span>
              </span>
              <span className="flex items-center gap-3 text-zinc-500">
                {resume.uploaded_at !== null && formatDate(resume.uploaded_at)}
                <ParseStatusBadge status={resume.parse_status} />
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ParseStatusBadge({ status }: { status: ParseStatus }) {
  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${PARSE_STATUS_COLORS[status]}`}
    >
      {PARSE_STATUS_LABELS[status]}
    </span>
  );
}
