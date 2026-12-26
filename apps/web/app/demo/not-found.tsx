import Link from "next/link";

import { primaryButton } from "@/components/styles";
import { DEMO } from "@/lib/nav";

export default function DemoNotFound() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col items-center gap-4 px-4 py-24 text-center">
      <h1 className="text-4xl">Page not found</h1>
      <p className="text-muted">The demo doesn&apos;t have this page.</p>
      <Link href={DEMO} className={primaryButton}>
        Go to the demo&apos;s home page
      </Link>
    </main>
  );
}
