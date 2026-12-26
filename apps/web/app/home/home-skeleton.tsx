/** Gray shapes in the layout of the dashboard, shown while the real one loads. */
export function HomeSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading your dashboard"
      className="flex animate-pulse flex-col gap-6 motion-reduce:animate-none"
    >
      <div className="h-10 w-72 max-w-full rounded-xl bg-gray" />
      <div className="h-14 rounded-2xl bg-gray" />
      <div className="h-44 rounded-2xl bg-gray" />
      <div className="grid gap-6 lg:grid-cols-[5fr_3fr]">
        <div className="h-72 rounded-2xl bg-gray" />
        <div className="h-72 rounded-2xl bg-gray" />
      </div>
    </div>
  );
}
