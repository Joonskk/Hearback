import type { Metadata } from "next";
import { Suspense } from "react";

import { ResumePicker, SelectedResume } from "@/app/resumes/resume-view";
import { PageSkeleton } from "@/components/page-skeleton";
import { DEMO_RESUMES } from "@/lib/demo/resumes";
import { DEMO } from "@/lib/nav";

export const metadata: Metadata = { title: "Resumes" };

export default function DemoResumesPage({
  searchParams,
}: PageProps<"/demo/resumes">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <div>
        <h1 className="text-4xl">Resumes</h1>
        <p className="mt-2 text-muted">
          With an account, you upload a PDF and Claude turns it into a profile
          like these.
        </p>
      </div>
      <Suspense fallback={<PageSkeleton />}>
        <Resumes searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function Resumes({
  searchParams,
}: {
  searchParams: PageProps<"/demo/resumes">["searchParams"];
}) {
  const { id } = await searchParams;
  // An unknown id shows the newest resume, like no id at all.
  const resume = DEMO_RESUMES.find((item) => item.id === id) ?? DEMO_RESUMES[0];

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[1fr_2fr]">
      <ResumePicker resumes={DEMO_RESUMES} selectedId={resume.id} base={DEMO} />
      <SelectedResume resume={resume} />
    </div>
  );
}
