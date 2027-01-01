import type { ComponentProps } from "react";

import { field } from "@/components/styles";

/** A dropdown with our own arrow: the browser's arrow ignores the padding. */
export function Select(props: ComponentProps<"select">) {
  return (
    <span className="relative">
      <select {...props} className={`${field} appearance-none pr-11`} />
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
        className="pointer-events-none absolute top-1/2 right-4 size-4 -translate-y-1/2"
      >
        <path d="M6 9l6 6 6-6" />
      </svg>
    </span>
  );
}
