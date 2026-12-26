import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { ApplicationView } from "@/app/applications/[id]/application-view";
import { getApplication } from "@/app/applications/[id]/get-application";
import { StatusChanger } from "@/app/applications/[id]/status-changer";
import { BackLink } from "@/components/back-link";
import { PageSkeleton } from "@/components/page-skeleton";
import { secondaryButton } from "@/components/styles";

export const metadata: Metadata = { title: "Application" };

export default function ApplicationPage({
  params,
}: PageProps<"/applications/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <BackLink href="/applications" label="Applications" />
      <Suspense fallback={<PageSkeleton />}>
        <ApplicationDetails params={params} />
      </Suspense>
    </main>
  );
}

async function ApplicationDetails({
  params,
}: {
  params: PageProps<"/applications/[id]">["params"];
}) {
  const { id } = await params;
  const application = await getApplication(id);

  return (
    <ApplicationView
      application={application}
      editButton={
        <Link
          href={`/applications/${application.id}/edit`}
          className={secondaryButton}
        >
          Edit
        </Link>
      }
      statusCard={
        <StatusChanger id={application.id} status={application.status} />
      }
    />
  );
}
