export const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/applications", label: "Applications" },
  { href: "/ask", label: "Ask" },
  { href: "/resumes", label: "Resumes" },
];

/** Is this link's section the one being viewed? "/applications/123" is in "/applications". */
export function isActive(href: string, pathname: string): boolean {
  if (href === "/") {
    return pathname === "/";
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
