import Link from "next/link";

import { Dropdown } from "@/components/dropdown";
import { NavLinks } from "@/components/nav-bar";

/** Looks like the account menu, but there's no account behind it. */
export function DemoMenu() {
  return (
    <Dropdown>
      <summary
        aria-label="Demo menu"
        className="grid size-9 cursor-pointer list-none place-items-center rounded-full bg-soft text-sm font-semibold text-soft-ink [&::-webkit-details-marker]:hidden"
      >
        AR
      </summary>
      <div className="absolute right-0 z-10 mt-3 flex w-60 flex-col gap-1 rounded-2xl border bg-card p-3 shadow-lg">
        <div className="flex flex-col gap-1 border-b pb-2 sm:hidden">
          <NavLinks />
        </div>
        <p className="truncate px-3 py-1 text-sm text-muted">
          alex@example.com
        </p>
        <Link
          href="/welcome"
          className="rounded-full px-3 py-1.5 text-sm font-medium hover:bg-panel"
        >
          Leave the demo
        </Link>
      </div>
    </Dropdown>
  );
}
