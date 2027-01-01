import Link from "next/link";
import { connection } from "next/server";

import { auth, signOut } from "@/auth";
import { Dropdown } from "@/components/dropdown";
import { NavLinks } from "@/components/nav-bar";
import { initials } from "@/lib/nav";

export async function AccountMenu() {
  // Mark this as request-time before Auth.js re-encrypts the session cookie.
  await connection();

  const session = await auth();
  if (session === null) {
    return null;
  }
  const { name, email } = session.user;

  return (
    <Dropdown>
      <summary
        aria-label="Account menu"
        className="grid size-9 cursor-pointer list-none place-items-center rounded-full bg-soft text-sm font-semibold text-soft-ink [&::-webkit-details-marker]:hidden"
      >
        {initials(name, email ?? "")}
      </summary>
      <div className="absolute right-0 z-10 mt-3 flex w-60 flex-col gap-1 rounded-2xl border bg-card p-3 shadow-lg">
        <div className="flex flex-col gap-1 border-b pb-2 sm:hidden">
          <NavLinks />
        </div>
        <p className="truncate px-3 py-1 text-sm text-muted">{email}</p>
        <Link
          href="/settings"
          className="rounded-full px-3 py-1.5 text-sm font-medium hover:bg-panel"
        >
          Settings
        </Link>
        <form
          action={async () => {
            "use server";
            await signOut({ redirectTo: "/welcome" });
          }}
        >
          <button
            type="submit"
            className="w-full cursor-pointer rounded-full px-3 py-1.5 text-left text-sm font-medium hover:bg-panel"
          >
            Sign out
          </button>
        </form>
      </div>
    </Dropdown>
  );
}
