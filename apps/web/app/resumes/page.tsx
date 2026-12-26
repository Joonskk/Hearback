import type { Metadata } from "next";
import { Suspense } from "react";

import { DeleteButton } from "@/app/resumes/delete-button";
import { RenameForm } from "@/app/resumes/rename-form";
import { ResumeUploader } from "@/app/resumes/resume-uploader";
import { ResumePicker, SelectedResume } from "@/app/resumes/resume-view";
import { PageSkeleton } from "@/components/page-skeleton";
import { apiFetch } from "@/lib/api";
import type { Resume, ResumeDetail } from "@/lib/resumes";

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
      <SelectedResume
        resume={resume}
        // key: a fresh, closed form after a rename or when you pick another resume.
        renameForm={
          <RenameForm
            key={`${resume.id} ${resume.name}`}
            id={resume.id}
            name={resume.name}
          />
        }
        deleteButton={
          <DeleteButton key={resume.id} id={resume.id} name={resume.name} />
        }
      />
    </div>
  );
}
