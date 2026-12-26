export function FieldError({ message }: { message: string | undefined }) {
  if (message === undefined) {
    return null;
  }
  return (
    <p role="alert" className="text-sm font-normal text-red-ink">
      {message}
    </p>
  );
}
