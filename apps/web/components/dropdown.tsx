"use client";

import { type ReactNode, useEffect, useRef } from "react";

/** A <details> that also closes when you click outside it or press Escape. */
export function Dropdown({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    function closeOnOutsideClick(event: PointerEvent) {
      const details = ref.current;
      if (details !== null && !details.contains(event.target as Node)) {
        details.open = false;
      }
    }
    function closeOnEscape(event: KeyboardEvent) {
      const details = ref.current;
      if (event.key === "Escape" && details !== null && details.open) {
        details.open = false;
        // Back to the button, so keyboard users don't lose their place.
        details.querySelector("summary")?.focus();
      }
    }

    document.addEventListener("pointerdown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, []);

  return (
    <details ref={ref} className="relative">
      {children}
    </details>
  );
}
