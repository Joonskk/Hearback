export const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/applications", label: "Applications" },
  { href: "/ask", label: "Ask" },
  { href: "/resumes", label: "Resumes" },
];

/** The public demo has the same pages under /demo, with made-up data. */
export const DEMO = "/demo";

export function isDemo(pathname: string): boolean {
  return pathname === DEMO || pathname.startsWith(`${DEMO}/`);
}

/** The same links inside the demo: "/ask" → "/demo/ask", "/" → "/demo". */
export const DEMO_NAV_LINKS = NAV_LINKS.map((link) => ({
  ...link,
  href: link.href === "/" ? DEMO : `${DEMO}${link.href}`,
}));

/** Is this link's section the one being viewed? "/applications/123" is in "/applications". */
export function isActive(href: string, pathname: string): boolean {
  // Every page is under a home page, so those match only themselves.
  if (href === "/" || href === DEMO) {
    return pathname === href;
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

/** "Alex Rivera" → "AR", "Alex" → "A". Falls back to the email's first letter. */
export function initials(
  name: string | null | undefined,
  email: string,
): string {
  const words = (name ?? "").split(" ").filter((word) => word !== "");
  if (words.length === 0) {
    return email.charAt(0).toUpperCase();
  }
  const first = words[0].charAt(0);
  const last = words.length > 1 ? words[words.length - 1].charAt(0) : "";
  return (first + last).toUpperCase();
}

/** "Alex Rivera" → "Alex". */
export function firstName(name: string | null | undefined): string | undefined {
  return (name ?? "").split(" ").find((word) => word !== "");
}
