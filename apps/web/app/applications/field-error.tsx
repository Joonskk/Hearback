export function FieldError({ message }: { message: string | undefined }) {
  if (message === undefined) {
    return null;
  }
  return <p className="text-sm text-red-700">{message}</p>;
}
