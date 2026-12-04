import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { DeleteButton } from "@/app/applications/[id]/edit/delete-button";
import { EditForm } from "@/app/applications/[id]/edit/edit-form";
import { apiFetch } from "@/lib/api";
import { ApiError } from "@/lib/api-error";
import type { Application } from "@/lib/applications";

export default function EditApplicationPage({
  params,
}: PageProps<"/applications/[id]/edit">) {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-col gap-6 p-8">
      <Link href="/applications" className="text-sm underline">
        ← Back to applications
      </Link>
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
      <div>
        <h1 className="text-2xl font-semibold">{application.company_name}</h1>
        <p className="text-zinc-600">{application.title}</p>
        <p className="mt-1 text-xs text-zinc-500">
          Company, title and URL can&apos;t be edited. Delete and log it again
          if they&apos;re wrong.
        </p>
      </div>
      <EditForm application={application} />
      <DeleteButton id={application.id} />
    </>
  );
}

async function getApplication(id: string): Promise<Application> {
  try {
    return await apiFetch<Application>(`/applications/${id}`);
  } catch (error) {
    // 404: not yours or doesn't exist. 422: the id isn't a valid UUID.
    if (
      error instanceof ApiError &&
      (error.status === 404 || error.status === 422)
    ) {
      notFound();
    }
    throw error;
  }
}
