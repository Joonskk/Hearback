import Link from "next/link";
import { Suspense } from "react";

import { DeleteButton } from "@/app/applications/[id]/edit/delete-button";
import { EditForm } from "@/app/applications/[id]/edit/edit-form";
import { getApplication } from "@/app/applications/[id]/get-application";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Edit application" };

export default function EditApplicationPage({
  params,
}: PageProps<"/applications/[id]/edit">) {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-col gap-6 p-8">
      <Suspense fallback={<p>Loading…</p>}>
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
      <Link href={`/applications/${id}`} className="text-sm underline">
        ← Back to application
      </Link>
      <div>
        <h1 className="text-3xl">{application.company_name}</h1>
        <p className="text-muted">{application.title}</p>
        <p className="mt-1 text-xs text-muted">
          Company, title and URL can&apos;t be edited. Delete and log it again
          if they&apos;re wrong.
        </p>
      </div>
      <EditForm application={application} />
      <DeleteButton id={application.id} />
    </>
  );
}
