import { connection } from "next/server";
import { Suspense } from "react";

import { AskBox } from "@/app/home/ask-box";
import { GetStarted } from "@/app/home/get-started";
import { HomeSkeleton } from "@/app/home/home-skeleton";
import { RecentCard, ResumesCard, StatusCard } from "@/app/home/cards";
import { auth } from "@/auth";
import { apiFetch } from "@/lib/api";
import {
  type Application,
  type StatusCounts,
  totalCount,
} from "@/lib/applications";
import { firstName } from "@/lib/nav";
import type { Resume } from "@/lib/resumes";

export default function HomePage() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <Suspense fallback={<HomeSkeleton />}>
        <Dashboard />
      </Suspense>
    </main>
  );
}

async function Dashboard() {
  // Mark this as request-time before Auth.js re-encrypts the session cookie.
  await connection();

  // All of these start together, so the page waits for the slowest one, not for the sum.
  const [session, counts, recent, resumes] = await Promise.all([
    auth(),
    apiFetch<StatusCounts>("/applications/counts"),
    apiFetch<Application[]>("/applications/recent?limit=4"),
    apiFetch<Resume[]>("/resumes"),
  ]);
  const name = firstName(session?.user.name);

  if (totalCount(counts) === 0 && resumes.length === 0) {
    return <GetStarted name={name} />;
  }

  return (
    <>
      <h1 className="text-4xl">
        {name === undefined ? "Welcome back" : `Welcome back, ${name}`}
      </h1>
      <AskBox />
      <StatusCard counts={counts} />
      <div className="grid items-start gap-6 lg:grid-cols-[5fr_3fr]">
        <RecentCard applications={recent} />
        <ResumesCard resumes={resumes} />
      </div>
    </>
  );
}
