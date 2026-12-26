import type { Metadata } from "next";

import { ApplicationForm } from "@/app/applications/new/application-form";
import { BackLink } from "@/components/back-link";

export const metadata: Metadata = { title: "Add application" };

export default function NewApplicationPage() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-6 px-4 py-10">
      <BackLink href="/applications" label="Applications" />
      <h1 className="text-4xl">Add application</h1>
      <ApplicationForm />
    </main>
  );
}
