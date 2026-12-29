import type { Metadata } from "next";
import { Suspense } from "react";

import { ApplicationRows } from "@/app/applications/application-rows";
import { ListSkeleton } from "@/app/applications/list-skeleton";
import { StatusFilter } from "@/app/applications/status-filter";
import { demoApplications, demoCounts } from "@/lib/demo/applications";
import { DEMO } from "@/lib/nav";
import { parseStatus } from "@/lib/status";

export const metadata: Metadata = { title: "Applications" };

export default function DemoApplicationsPage({
  searchParams,
}: PageProps<"/demo/applications">) {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <h1 className="text-4xl">Applications</h1>
      <Suspense fallback={<ListSkeleton />}>
        <ApplicationList searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function ApplicationList({
  searchParams,
}: {
  searchParams: PageProps<"/demo/applications">["searchParams"];
}) {
  const status = parseStatus((await searchParams).status);

  return (
    <>
      <StatusFilter current={status} counts={demoCounts()} base={DEMO} />
      <ApplicationRows
        initialItems={demoApplications(status)}
        initialCursor={null}
        query={{ status }}
        base={DEMO}
      />
    </>
  );
}
