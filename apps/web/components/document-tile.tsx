/** The icon for a resume, the same size as a company tile. */
export function DocumentTile() {
  return (
    <span
      aria-hidden="true"
      className="grid size-10 shrink-0 place-items-center rounded-xl bg-soft text-soft-ink"
    >
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="size-5"
      >
        <path d="M6 3h8l5 5v13H6zM14 3v5h5M9 13h7M9 17h5" />
      </svg>
    </span>
  );
}
