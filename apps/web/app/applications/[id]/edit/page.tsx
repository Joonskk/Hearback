import type { Metadata } from "next";
import { Suspense } from "react";

import { DeleteButton } from "@/app/applications/[id]/edit/delete-button";
import { EditForm } from "@/app/applications/[id]/edit/edit-form";
import { getApplication } from "@/app/applications/[id]/get-application";
import { BackLink } from "@/components/back-link";
import { PageSkeleton } from "@/components/page-skeleton";

export const metadata: Metadata = { title: "Edit application" };

export default function EditApplicationPage({
  params,
}: PageProps<"/applications/[id]/edit">) {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-6 px-4 py-10">
      <Suspense fallback={<PageSkeleton />}>
        <EditApplication params={params} />
      </Suspense>
    </main>
  );
}

async function EditApplication({
  params,
}: {
  params: PageProps<"/applications/[id]/edit">["params"];
}) {
  const { id } = await params;
  const application = await getApplication(id);

  return (
    <>
      <BackLink href={`/applications/${id}`} label={application.company_name} />
      <div>
        <h1 className="text-4xl">Edit application</h1>
        <p className="mt-1 text-lg text-muted">{application.title}</p>
        <p className="mt-1 text-sm text-muted">
          Company, title and URL can&apos;t be edited. Delete and log it again
          if they&apos;re wrong.
        </p>
      </div>
      <EditForm application={application} />
      <DeleteButton id={application.id} />
    </>
  );
}
