import Link from "next/link";

import { card, primaryButton, secondaryButton } from "@/components/styles";

/** What a new user sees instead of a dashboard full of zeros. */
export function GetStarted({ name }: { name: string | undefined }) {
  return (
    <>
      <div>
        <h1 className="text-4xl">
          {name === undefined ? "Welcome" : `Welcome, ${name}`}
        </h1>
        <p className="mt-3 max-w-xl text-lg text-muted">
          Hearback answers questions about your job search. Give it something to
          read first.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <section className={`${card} flex flex-col items-start`}>
          <h2 className="text-2xl">Add an application</h2>
          <p className="mt-2 mb-5 text-muted">
            Paste the job description too, so you can ask about it later.
          </p>
          <Link href="/applications/new" className={`${primaryButton} mt-auto`}>
            Add application
          </Link>
        </section>
        <section className={`${card} flex flex-col items-start`}>
          <h2 className="text-2xl">Upload your resume</h2>
          <p className="mt-2 mb-5 text-muted">
            A PDF becomes a profile with your experience, projects and skills.
          </p>
          <Link href="/resumes" className={`${secondaryButton} mt-auto`}>
            Upload a resume
          </Link>
        </section>
      </div>
    </>
  );
}
