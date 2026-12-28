import type {
  ApplicationDetail,
  ApplicationEvent,
  StatusCounts,
} from "@/lib/applications";
import type { Status } from "@/lib/status";

// Made-up applications for the public demo. The companies are real, everything else isn't.

type Sample = {
  id: string;
  company: string;
  title: string;
  /** Every status in order, starting with "applied". */
  history: { status: Status; on: string; note?: string }[];
  notes?: string;
  description: string;
};

const SAMPLES: Sample[] = [
  {
    id: "google",
    company: "Google",
    title: "Software Engineer Intern",
    history: [
      { status: "applied", on: "2026-11-20" },
      { status: "assessment", on: "2026-12-04" },
      {
        status: "interview",
        on: "2026-12-22",
        note: "Two 45-minute interviews on January 8",
      },
    ],
    notes:
      "Recruiter call on December 21.\nTwo interviews on January 8: one on data structures, one on system design basics.\nPractice graphs and talking through trade-offs out loud.\nAsk which team the internship is on.",
    description:
      "About the role\nJoin a team that builds tools used by developers inside the company.\n\nWhat you'll do\n- Design, test and ship one project from start to finish\n- Write code in Python or Go and review your teammates' changes\n\nRequirements\n- Working toward a degree in a technical field\n- Solid grasp of data structures and algorithms",
  },
  {
    id: "spotify",
    company: "Spotify",
    title: "Backend Engineer Intern",
    history: [
      { status: "applied", on: "2026-10-28" },
      { status: "interview", on: "2026-11-18" },
      { status: "offer", on: "2026-12-20", note: "Reply by January 15" },
    ],
    notes:
      "Offer on December 20. Reply by January 15.\nThe team works on playlists. Hybrid, two days a week in the office.",
    description:
      "About the role\nHelp build the services behind playlists.\n\nWhat you'll do\n- Add features to backend services written in Java and Python\n- Measure how your changes perform for listeners\n\nRequirements\n- Experience building an API, in a class or on your own\n- Curiosity about how large systems stay reliable",
  },
  {
    id: "netflix",
    company: "Netflix",
    title: "Data Platform Intern",
    history: [
      { status: "applied", on: "2026-12-01" },
      {
        status: "assessment",
        on: "2026-12-18",
        note: "Take-home, due December 29",
      },
    ],
    notes:
      "Take-home is due December 29. It takes about three hours.\nUse the README to explain what I'd do with more time.",
    description:
      "Overview\nOur platform uses Kafka to stream viewing events to the teams that need them.\n\nWhat you'll do\n- Build a monitoring page for data pipelines\n- Improve how the platform handles late events\n\nRequirements\n- Java or Python\n- Comfortable with SQL",
  },
  {
    id: "stripe",
    company: "Stripe",
    title: "Software Engineer Intern",
    history: [
      { status: "applied", on: "2026-11-12" },
      { status: "interview", on: "2026-12-16" },
    ],
    notes:
      "Recruiter call went well. They care a lot about clear writing and API design.\nNext: a pair-programming session on January 6, in my own editor.",
    description:
      "About the role\nWork on the APIs that businesses use to accept payments.\n\nWhat you'll do\n- Ship changes to a public API with your team\n- Write the documentation for what you build\n\nRequirements\n- Experience with any backend language\n- Clear written communication",
  },
  {
    id: "meta",
    company: "Meta",
    title: "Machine Learning Engineer Intern",
    history: [
      { status: "applied", on: "2026-11-30" },
      { status: "assessment", on: "2026-12-14" },
    ],
    description:
      "About the role\nTrain and ship ranking models with a product team.\n\nWhat you'll do\n- Run experiments and explain the results\n- Turn a prototype into something that runs every day\n\nRequirements\n- Python and PyTorch\n- Coursework in machine learning or statistics",
  },
  {
    id: "uber",
    company: "Uber",
    title: "Backend Engineer Intern",
    history: [{ status: "applied", on: "2026-12-12" }],
    description:
      "About the role\nBuild services that keep riders and drivers up to date.\n\nWhat you'll do\n- Process trip updates as they happen\n- Add tests and alerts to an existing service\n\nRequirements\n- Go, Java or Python\n- Interest in Kafka or another streaming system",
  },
  {
    id: "nvidia",
    company: "NVIDIA",
    title: "Systems Software Intern",
    history: [{ status: "applied", on: "2026-12-10" }],
    description:
      "About the role\nWork on the software that sits between applications and the GPU.\n\nWhat you'll do\n- Find and fix performance problems\n- Write tools that other engineers use to debug\n\nRequirements\n- C or C++\n- Operating systems coursework",
  },
  {
    id: "figma",
    company: "Figma",
    title: "Product Engineer Intern",
    history: [{ status: "applied", on: "2026-12-08" }],
    description:
      "About the role\nBuild features that designers use every day.\n\nWhat you'll do\n- Take a small feature from idea to launch\n- Work closely with a designer\n\nRequirements\n- TypeScript and React\n- An eye for detail",
  },
  {
    id: "notion",
    company: "Notion",
    title: "Full Stack Engineer Intern",
    history: [{ status: "applied", on: "2026-12-05" }],
    description:
      "About the role\nWork across the editor and the services behind it.\n\nWhat you'll do\n- Build features in TypeScript, from the page to the database\n- Talk to users about what you ship\n\nRequirements\n- TypeScript, React and PostgreSQL\n- A project you can show us",
  },
  {
    id: "datadog",
    company: "Datadog",
    title: "Software Engineer Intern",
    history: [
      { status: "applied", on: "2026-11-02" },
      { status: "assessment", on: "2026-11-13" },
      { status: "rejected", on: "2026-12-02" },
    ],
    notes:
      "Ran out of time on the second assessment question. Practice under a timer.",
    description:
      "About the role\nHelp customers see what their systems are doing.\n\nWhat you'll do\n- Build integrations that collect metrics\n- Join your team's on-call shadowing\n\nRequirements\n- Python or Go\n- Basic knowledge of Linux and networking",
  },
  {
    id: "microsoft",
    company: "Microsoft",
    title: "Software Engineer Intern",
    history: [
      { status: "applied", on: "2026-10-20" },
      { status: "rejected", on: "2026-11-25" },
    ],
    description:
      "About the role\nJoin a cloud services team for the summer.\n\nWhat you'll do\n- Deliver one feature with the help of a mentor\n- Present your work at the end of the internship\n\nRequirements\n- C#, Java or C++\n- Data structures coursework",
  },
  {
    id: "airbnb",
    company: "Airbnb",
    title: "Software Engineer Intern",
    history: [
      { status: "applied", on: "2026-10-15" },
      { status: "stale", on: "2026-11-14" },
    ],
    description:
      "About the role\nImprove how guests find a place to stay.\n\nWhat you'll do\n- Build search features for the web\n- Run experiments and learn from them\n\nRequirements\n- JavaScript or TypeScript\n- Experience with a web framework",
  },
];

/** The date as the API writes it: "2026-12-20" → "2026-12-20T00:00:00Z". */
function at(day: string): string {
  return `${day}T00:00:00Z`;
}

function toApplication(sample: Sample): ApplicationDetail {
  const { id, history } = sample;
  const events = history.map((step, index): ApplicationEvent => ({
    id: `${id}-${index}`,
    type: index === 0 ? "created" : "status_changed",
    from_status: index === 0 ? null : history[index - 1].status,
    to_status: step.status,
    // Only the system marks an application stale.
    source: step.status === "stale" ? "system" : "manual",
    occurred_at: at(step.on),
    details: step.note === undefined ? {} : { note: step.note },
  }));
  const first = events[0].occurred_at;
  const last = events[events.length - 1].occurred_at;

  return {
    id,
    status: history[history.length - 1].status,
    company_name: sample.company,
    title: sample.title,
    location: null,
    url: null,
    source: "manual",
    applied_at: first,
    last_event_at: last,
    created_at: first,
    updated_at: last,
    notes: sample.notes ?? null,
    description: sample.description,
    events: events.reverse(), // newest first, like the API
  };
}

const APPLICATIONS = SAMPLES.map(toApplication);

/** The most recently applied first, like the real list. */
export function demoApplications(status?: Status): ApplicationDetail[] {
  return APPLICATIONS.filter(
    (application) => status === undefined || application.status === status,
  ).sort((a, b) => b.applied_at.localeCompare(a.applied_at));
}

export function demoApplication(id: string): ApplicationDetail | undefined {
  return APPLICATIONS.find((application) => application.id === id);
}

export function demoRecent(limit: number): ApplicationDetail[] {
  return [...APPLICATIONS]
    .sort((a, b) => b.last_event_at.localeCompare(a.last_event_at))
    .slice(0, limit);
}

export function demoCounts(): StatusCounts {
  const counts: StatusCounts = {
    applied: 0,
    assessment: 0,
    interview: 0,
    offer: 0,
    rejected: 0,
    stale: 0,
  };
  for (const application of APPLICATIONS) {
    counts[application.status] += 1;
  }
  return counts;
}
