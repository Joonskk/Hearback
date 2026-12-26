/** Gray shapes in the layout of a page with two columns, shown while it loads. */
export function PageSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading"
      className="flex animate-pulse flex-col gap-6 motion-reduce:animate-none"
    >
      <div className="h-14 w-72 max-w-full rounded-2xl bg-gray" />
      <div className="grid gap-6 lg:grid-cols-[5fr_3fr]">
        <div className="h-80 rounded-2xl bg-gray" />
        <div className="h-80 rounded-2xl bg-gray" />
      </div>
    </div>
  );
}
