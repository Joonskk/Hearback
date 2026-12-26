"use client";

import { THEME_KEY } from "@/lib/theme";

function toggleTheme() {
  const root = document.documentElement;
  const next = root.dataset.theme === "dark" ? "light" : "dark";
  root.dataset.theme = next;
  try {
    localStorage.setItem(THEME_KEY, next);
  } catch {
    // Storage can be blocked. The button still works until the page reloads.
  }
}

function fadeToOtherTheme() {
  // Older browsers can't fade between two versions of a page, so they switch right away.
  if (typeof document.startViewTransition !== "function") {
    toggleTheme();
    return;
  }
  document.startViewTransition(toggleTheme);
}

export function ThemeButton() {
  return (
    <button
      type="button"
      onClick={fadeToOtherTheme}
      aria-label="Switch between light and dark mode"
      className="grid size-9 cursor-pointer place-items-center rounded-full text-muted hover:bg-panel hover:text-foreground"
    >
      {/* Both icons are here and CSS shows one, so the server doesn't need to know the theme. */}
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
        className="size-5 dark:hidden"
      >
        <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />
      </svg>
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        aria-hidden="true"
        className="hidden size-5 dark:block"
      >
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
      </svg>
    </button>
  );
}
