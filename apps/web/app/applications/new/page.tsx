import Link from "next/link";

import { ApplicationForm } from "@/app/applications/new/application-form";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Add application" };

export default function NewApplicationPage() {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-col gap-6 p-8">
      <Link href="/applications" className="text-sm underline">
        ← Back to applications
      </Link>
      <h1 className="text-3xl">Add application</h1>
      <ApplicationForm />
    </main>
  );
}
