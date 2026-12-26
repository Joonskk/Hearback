/** Gray shapes in the layout of the list, shown while the real one loads. */
export function ListSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading applications"
      className="flex animate-pulse flex-col gap-6 motion-reduce:animate-none"
    >
      <div className="flex flex-wrap gap-2">
        {[1, 2, 3, 4, 5, 6, 7].map((pill) => (
          <div key={pill} className="h-9 w-24 rounded-full bg-gray" />
        ))}
      </div>
      <div className="divide-y rounded-2xl border bg-card">
        {[1, 2, 3, 4, 5].map((row) => (
          <div key={row} className="flex items-center gap-4 px-4 py-4 sm:px-6">
            <div className="size-10 shrink-0 rounded-xl bg-gray" />
            <div className="flex flex-1 flex-col gap-2">
              <div className="h-4 w-32 rounded bg-gray" />
              <div className="h-3 w-48 max-w-full rounded bg-gray" />
            </div>
            <div className="h-5 w-16 rounded-full bg-gray" />
          </div>
        ))}
      </div>
    </div>
  );
}
