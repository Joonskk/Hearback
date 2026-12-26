export function FieldError({ message }: { message: string | undefined }) {
  if (message === undefined) {
    return null;
  }
  return <p className="text-sm text-red-ink">{message}</p>;
}
