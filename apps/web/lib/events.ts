import type { ApplicationEvent } from "@/lib/applications";
import { statusLabel } from "@/lib/status";

/** One line of history, e.g. "Applied → Interview". */
export function describeEvent(event: ApplicationEvent): string {
  if (event.type === "created") {
    return "Logged the application";
  }
  if (
    event.type === "status_changed" &&
    event.from_status !== null &&
    event.to_status !== null
  ) {
    return `${statusLabel(event.from_status)} → ${statusLabel(event.to_status)}`;
  }
  if (event.type === "note") {
    return "Updated notes";
  }
  return event.type;
}
