"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { Logo } from "@/components/logo";
import { ThemeButton } from "@/components/theme-button";
import { DEMO, DEMO_NAV_LINKS, isActive, isDemo, NAV_LINKS } from "@/lib/nav";

/** The signed-in app's bar. The landing page and the demo have their own. */
export function NavBar({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  if (pathname === "/welcome" || isDemo(pathname)) {
    return null;
  }
  return <NavFrame>{children}</NavFrame>;
}

/** The bar itself. The children go at the end: the account menu, or the demo's menu. */
export function NavFrame({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-20 px-4 pt-4">
      <nav
        aria-label="Main"
        className="mx-auto flex max-w-5xl items-center gap-1 rounded-full border bg-card py-2 pr-2 pl-5 shadow-sm"
      >
        <Link
          href={isDemo(pathname) ? DEMO : "/"}
          className="mr-4 rounded-full"
        >
          <Logo />
        </Link>
        <div className="hidden gap-1 sm:flex">
          <NavLinks />
        </div>
        <div className="ml-auto flex items-center gap-1">
          <ThemeButton />
          {/* key: a new page gets a fresh menu, so it closes after you click a link. */}
          <div key={pathname}>{children}</div>
        </div>
      </nav>
    </header>
  );
}

export function NavLinks() {
  const pathname = usePathname();

  const links = isDemo(pathname) ? DEMO_NAV_LINKS : NAV_LINKS;

  return links.map((link) => {
    const active = isActive(link.href, pathname);
    return (
      <Link
        key={link.href}
        href={link.href}
        aria-current={active ? "page" : undefined}
        className={`rounded-full px-3 py-1.5 text-sm font-medium ${
          active ? "bg-soft text-soft-ink" : "text-muted hover:text-foreground"
        }`}
      >
        {link.label}
      </Link>
    );
  });
}
