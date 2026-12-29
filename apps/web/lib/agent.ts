import type { Application, ApplicationFilters } from "@/lib/applications";
import type { Status } from "@/lib/status";

/** POST /agent (mirrors AgentResponse in the API). */
export type AgentResponse = {
  conversation_id: string;
  answer: string;
  steps: Step[];
  sources: Source[]; // sources[0] is [1] in the answer
  blocks: Block[];
  stopped_early: boolean;
};

/** One tool call on the way to the answer. */
export type Step = { tool: string; arguments: Record<string, unknown> };

/** One source under an answer. source is "job_posting:<id>", "resume:<id>" and so on. */
export type Source = { source: string; title: string; text: string };

/** Something the page shows below an answer. "type" says which kind it is. */
export type Block = JobListBlock | StatusProposalBlock;

export type JobListBlock = {
  type: "job_list";
  filters: ApplicationFilters;
  oldest_first: boolean;
  total: number;
  items: Application[];
  next_cursor: string | null;
};

export type StatusProposalBlock = {
  type: "status_proposal";
  id: string;
  application: Application;
  from_status: Status;
  to_status: Status;
  decision: "approved" | "dismissed" | null;
};

/** What a step did, in words: "Checked your applications (mentions: Python)". */
export function describeStep({ tool, arguments: args }: Step): string {
  switch (tool) {
    case "list_applications":
      return `Checked your applications${describeFilters(args)}`;
    case "search_knowledge":
      return `Searched for “${args.query}”`;
    case "get_application":
      return "Read one application in full";
    case "get_resume":
      return "Read your resume";
    case "propose_status_change":
      return "Suggested a status change";
    default:
      return tool; // a new tool the page doesn't know yet
  }
}

/** These arguments only say how to show the list, not what to look for. */
const NOT_FILTERS = ["show_to_user", "oldest_first", "limit", "cursor"];

function describeFilters(args: Step["arguments"]): string {
  const filters = Object.entries(args)
    .filter(([name, value]) => value !== null && !NOT_FILTERS.includes(name))
    .map(([name, value]) => `${name.replaceAll("_", " ")}: ${value}`);
  return filters.length === 0 ? "" : ` (${filters.join(", ")})`;
}
