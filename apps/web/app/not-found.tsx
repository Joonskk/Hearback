import Link from "next/link";

import { primaryButton } from "@/components/styles";

export default function NotFound() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col items-center gap-4 px-4 py-24 text-center">
      <h1 className="text-4xl">Page not found</h1>
      <p className="text-muted">
        It may have been deleted, or the link is wrong.
      </p>
      <Link href="/" className={primaryButton}>
        Go home
      </Link>
    </main>
  );
}
