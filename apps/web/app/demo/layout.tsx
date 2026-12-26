import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { DemoMenu } from "@/app/demo/demo-menu";
import { NavFrame } from "@/components/nav-bar";

export const metadata: Metadata = {
  title: { default: "Demo · Hearback", template: "%s · Hearback demo" },
};

/**
 * The public demo: the real components, filled with the made-up data in lib/demo.
 * Pages in here must not call the API or the database.
 */
export default function DemoLayout({ children }: LayoutProps<"/demo">) {
  return (
    <>
      <p className="bg-soft px-4 py-2.5 text-center text-sm text-soft-ink">
        You&apos;re viewing a demo with made-up data.{" "}
        <Link href="/welcome" className="font-medium underline">
          Sign in
        </Link>{" "}
        to track your own search.
      </p>
      <Suspense>
        <NavFrame>
          <DemoMenu />
        </NavFrame>
      </Suspense>
      {children}
      <footer className="mx-auto mt-auto w-full max-w-5xl px-4 py-8 text-sm text-muted">
        Hearback isn&apos;t affiliated with the companies shown; logos belong to
        their owners.
      </footer>
    </>
  );
}
