"use client";

import { useSyncExternalStore } from "react";

import { formatDate, localTimeZone } from "@/lib/applications";

/** The user's day at the moment something happened, like "Dec 29, 2026". */
export function LocalDate({ iso }: { iso: string }) {
  // The server doesn't know the user's time zone, so it writes the UTC day.
  // The browser corrects it right after the page loads.
  const timeZone = useSyncExternalStore(
    neverChanges,
    localTimeZone,
    () => "UTC",
  );
  return <time dateTime={iso}>{formatDate(iso, timeZone)}</time>;
}

/** React asks to be told when the value changes. A time zone doesn't, so do nothing. */
function neverChanges() {
  return () => {};
}
