/** An error about a whole form or card. role="alert" makes screen readers read it out. */
export function ErrorBox({ message }: { message: string | null | undefined }) {
  if (message === null || message === undefined) {
    return null;
  }
  return (
    <p
      role="alert"
      className="rounded-xl bg-red px-4 py-3 text-sm text-red-ink"
    >
      {message}
    </p>
  );
}
