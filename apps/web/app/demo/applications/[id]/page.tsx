import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ApplicationView } from "@/app/applications/[id]/application-view";
import { StatusBadge } from "@/app/applications/status-badge";
import { BackLink } from "@/components/back-link";
import { card } from "@/components/styles";
import { demoApplication, demoApplications } from "@/lib/demo/applications";
import { DEMO } from "@/lib/nav";

export const metadata: Metadata = { title: "Application" };

/** Builds every sample application's page ahead of time. */
export function generateStaticParams() {
  return demoApplications().map((application) => ({ id: application.id }));
}

export default async function DemoApplicationPage({
  params,
}: PageProps<"/demo/applications/[id]">) {
  const application = demoApplication((await params).id);
  if (application === undefined) {
    notFound();
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <BackLink href={`${DEMO}/applications`} label="Applications" />
      <ApplicationView
        application={application}
        statusCard={
          <section className={card}>
            <div className="flex items-center justify-between gap-4">
              <h2 className="text-2xl">Status</h2>
              <StatusBadge status={application.status} />
            </div>
            <p className="mt-3 text-sm text-muted">
              With an account, you update the status here, and each change is
              added to the history.
            </p>
          </section>
        }
      />
    </main>
  );
}
