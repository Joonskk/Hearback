/** A speech bubble with an H in it, next to the name. */
export function Logo() {
  return (
    <span className="flex items-center gap-2 text-lg font-semibold tracking-tight">
      <svg
        width="24"
        height="24"
        viewBox="0 0 24 24"
        aria-hidden="true"
        className="text-brand"
      >
        <path
          d="M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-9l-5 5v-5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"
          fill="currentColor"
        />
        <path
          d="M8 13V7M8 10h8M16 13V7"
          fill="none"
          stroke="var(--card)"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
      </svg>
      Hearback
    </span>
  );
}
