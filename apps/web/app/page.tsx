import Link from "next/link";

import { card } from "@/components/styles";

const SECTIONS = [
  {
    href: "/applications",
    title: "Applications",
    description: "Every job you applied to, and where it stands.",
  },
  {
    href: "/ask",
    title: "Ask",
    description: "Questions about your postings, notes and resumes.",
  },
  {
    href: "/resumes",
    title: "Resumes",
    description: "Your uploaded resumes and what's in them.",
  },
];

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <h1 className="text-4xl">Welcome back</h1>
      <div className="grid gap-4 sm:grid-cols-3">
        {SECTIONS.map((section) => (
          <Link
            key={section.href}
            href={section.href}
            className={`${card} hover:bg-panel`}
          >
            <h2 className="text-xl">{section.title}</h2>
            <p className="mt-1 text-sm text-muted">{section.description}</p>
          </Link>
        ))}
      </div>
    </main>
  );
}
