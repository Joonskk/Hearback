import { LocalDate } from "@/components/local-date";
import { card } from "@/components/styles";
import { type ApplicationEvent, jobSourceLabel } from "@/lib/applications";
import { describeEvent } from "@/lib/events";
import { STATUS_DOTS } from "@/lib/status";

/** Everything that happened to an application, newest first. */
export function History({ events }: { events: ApplicationEvent[] }) {
  return (
    <section className={card}>
      <h2 className="mb-4 text-2xl">History</h2>
      <ol className="ml-1.5">
        {events.map((event) => (
          <li
            key={event.id}
            className="relative border-l-2 pb-5 pl-5 text-sm last:border-transparent last:pb-0"
          >
            <span
              aria-hidden="true"
              className={`absolute top-1 -left-[7px] size-3 rounded-full ${
                event.to_status === null
                  ? "bg-gray-ink"
                  : STATUS_DOTS[event.to_status]
              }`}
            />
            <p className="font-medium">
              {describeEvent(event)}
              {event.details.correction === true && (
                <span className="ml-2 rounded-full bg-yellow px-2 py-0.5 text-xs text-yellow-ink">
                  Correction
                </span>
              )}
            </p>
            {event.details.note !== undefined && (
              <p className="wrap-break-word text-muted">
                “{event.details.note}”
              </p>
            )}
            <p className="text-muted">
              <LocalDate iso={event.occurred_at} />
              {event.source !== "manual" &&
                ` · ${jobSourceLabel(event.source)}`}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
