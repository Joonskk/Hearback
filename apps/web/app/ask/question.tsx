/** The question as a chat bubble. */
export function Question({ text }: { text: string }) {
  return (
    <p className="max-w-[85%] self-end rounded-2xl rounded-br-sm bg-brand px-4 py-3 font-medium wrap-break-word whitespace-pre-wrap text-on-brand">
      {text}
    </p>
  );
}
