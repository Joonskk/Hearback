import type { Metadata } from "next";
import Link from "next/link";

import {
  SampleAnswer,
  SampleApplications,
  SampleResume,
} from "@/app/welcome/samples";
import { SignInButton } from "@/app/welcome/sign-in-button";
import { Logo } from "@/components/logo";
import { primaryButton, secondaryButton } from "@/components/styles";
import { ThemeButton } from "@/components/theme-button";

const TITLE = "Hearback: ask your job search anything";
const DESCRIPTION =
  "Keep your job postings, notes and resumes in one place, and get answers that show their sources.";

export const metadata: Metadata = {
  title: { absolute: TITLE },
  description: DESCRIPTION,
  openGraph: { title: TITLE, description: DESCRIPTION, type: "website" },
  twitter: { card: "summary_large_image" },
};

const GITHUB_URL = "https://github.com/Joonskk/Hearback";

// From evals/RESULTS.md and evals/AGENT.md in the API.
const RESULTS = [
  {
    number: "96%",
    text: "of questions rank the right source first, up from 63% with keyword search alone",
  },
  {
    number: "44 of 44",
    text: "test conversations handled correctly, with follow-ups and typos",
  },
  {
    number: "10 of 10",
    text: "hidden instructions in postings and notes ignored by the agent",
  },
];

const container = "mx-auto w-full max-w-5xl px-4";
const large = "px-6 py-3 text-base";

export default function WelcomePage() {
  return (
    <>
      <header className="sticky top-0 z-20 px-4 pt-4">
        <nav
          aria-label="Main"
          className="mx-auto flex max-w-5xl items-center gap-5 rounded-full border bg-card py-2 pr-2 pl-5 text-sm font-medium shadow-sm"
        >
          <a href="#top" className="rounded-full">
            <Logo />
          </a>
          <a
            href="#features"
            className="ml-2 hidden text-muted hover:text-foreground sm:block"
          >
            Features
          </a>
          <a
            href="#results"
            className="hidden text-muted hover:text-foreground sm:block"
          >
            Results
          </a>
          <a
            href={GITHUB_URL}
            className="hidden text-muted hover:text-foreground sm:block"
          >
            GitHub
          </a>
          <div className="ml-auto flex items-center gap-1">
            <ThemeButton />
            <SignInButton label="Sign in" className={primaryButton} />
          </div>
        </nav>
      </header>

      <main>
        <section
          className={`${container} grid items-center gap-10 py-14 lg:grid-cols-2`}
        >
          <div>
            <h1 className="text-5xl leading-none sm:text-6xl">
              Ask your job search anything.
            </h1>
            <p className="mt-6 text-lg text-muted">
              Hearback keeps your postings, notes and resumes in one place. Its
              AI agent answers questions about them, shows its sources, and
              suggests status updates for you to approve.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/demo" className={`${primaryButton} ${large}`}>
                Try the demo
              </Link>
              <SignInButton
                label="Sign in with Google"
                className={`${secondaryButton} ${large}`}
              />
            </div>
            <p className="mt-4 text-sm text-muted">
              The demo needs no account. Sign-in is open to invited testers for
              now.
            </p>
          </div>
          <div className="relative overflow-hidden rounded-3xl bg-linear-to-br from-hero-from to-hero-to px-4 py-12 sm:px-8 sm:py-20">
            <Rings />
            <div className="relative">
              <SampleAnswer />
            </div>
          </div>
        </section>

        <div id="features">
          <section className="bg-panel py-16">
            <div
              className={`${container} grid items-center gap-10 lg:grid-cols-[2fr_3fr]`}
            >
              <div>
                <h2 className="text-4xl">
                  Every application, and where it stands.
                </h2>
                <p className="mt-4 text-muted">
                  Log a job once. See its status at a glance, and keep the full
                  history of what happened and when.
                </p>
              </div>
              <SampleApplications />
            </div>
          </section>
          <section
            className={`${container} grid items-center gap-10 py-16 lg:grid-cols-[3fr_2fr]`}
          >
            <div className="lg:order-2">
              <h2 className="text-4xl">Upload a PDF, get a profile.</h2>
              <p className="mt-4 text-muted">
                Claude reads your resume into experience, projects and skills.
                Keep a separate version for each kind of role.
              </p>
            </div>
            <SampleResume />
          </section>
        </div>

        <section id="results" className="bg-[#18225a] py-16 text-white">
          <div className={container}>
            <h2 className="text-4xl">Built to be measured.</h2>
            <p className="mt-4 max-w-2xl text-white/80">
              Search blends keyword and vector results, then reranks them. Each
              step is tested on questions about made-up sample postings.
            </p>
            <dl className="mt-10 grid gap-8 sm:grid-cols-3">
              {RESULTS.map((result) => (
                <div key={result.number} className="flex flex-col-reverse">
                  <dt className="mt-2 text-white/80">{result.text}</dt>
                  <dd className="font-serif text-5xl">{result.number}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-10 border-t border-white/20 pt-5 text-sm text-white/80">
              Next.js, FastAPI, PostgreSQL with pgvector, AWS Lambda, Terraform
            </p>
          </div>
        </section>
      </main>

      <footer className={`${container} py-8 text-sm text-muted`}>
        <div className="flex items-center justify-between">
          <span className="text-foreground">
            <Logo />
          </span>
          <a href={GITHUB_URL} className="hover:underline">
            View the code on GitHub
          </a>
        </div>
        <p className="mt-4">
          The examples on this page are made up. Hearback isn&apos;t affiliated
          with the companies shown; logos belong to their owners.
        </p>
      </footer>
    </>
  );
}

const RING_COUNT = 13;
const SECONDS_BETWEEN_RINGS = 3;

/** Thin circles that keep spreading out from the corner, like a signal coming back. */
function Rings() {
  const rings = Array.from({ length: RING_COUNT }, (_, index) => index);
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 400 400"
      preserveAspectRatio="xMidYMid slice"
      className="absolute inset-0 size-full"
    >
      <g transform="translate(320 380)">
        {rings.map((ring) => (
          <circle
            key={ring}
            // Big enough to leave the picture before it starts over.
            r="520"
            fill="none"
            stroke="white"
            strokeOpacity="0.25"
            vectorEffect="non-scaling-stroke"
            className="animate-ring motion-reduce:[animation-play-state:paused]"
            style={{
              animationDuration: `${RING_COUNT * SECONDS_BETWEEN_RINGS}s`,
              // A negative delay starts each ring partway, so they're spread out from the first frame.
              animationDelay: `${-ring * SECONDS_BETWEEN_RINGS}s`,
            }}
          />
        ))}
      </g>
    </svg>
  );
}
