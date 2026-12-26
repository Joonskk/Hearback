import { StatusBadge } from "@/app/applications/status-badge";
import { CompanyTile } from "@/components/company-tile";
import { card } from "@/components/styles";
import { type Status, STATUS_DOTS, STATUSES, statusLabel } from "@/lib/status";

// Made-up data for the landing page.

const COUNTS: Record<Status, number> = {
  applied: 11,
  assessment: 3,
  interview: 4,
  offer: 1,
  rejected: 4,
  stale: 1,
};

const APPLICATIONS: { company: string; title: string; status: Status }[] = [
  {
    company: "NovaPay",
    title: "Backend Engineer Intern",
    status: "interview",
  },
  {
    company: "Cobalt Cloud",
    title: "Infrastructure Engineer Intern",
    status: "assessment",
  },
  {
    company: "Brightlane",
    title: "Frontend Engineer Intern",
    status: "applied",
  },
  {
    company: "Tidewater",
    title: "Platform Engineering Intern",
    status: "offer",
  },
];

const SKILLS = ["Python", "TypeScript", "React", "PostgreSQL", "Docker", "AWS"];

function Citation({ number }: { number: number }) {
  return (
    <span className="ml-1 inline-grid size-5 place-items-center rounded-md bg-soft text-xs font-semibold text-soft-ink">
      {number}
    </span>
  );
}

function Source({
  number,
  company,
  section,
}: {
  number: number;
  company: string;
  section: string;
}) {
  return (
    <div className="flex flex-1 items-center gap-3 rounded-2xl border bg-card p-3 shadow-lg">
      <CompanyTile name={company} />
      <div className="flex-1 text-sm">
        <p className="font-medium">{company}</p>
        <p className="text-muted">{section}</p>
      </div>
      <Citation number={number} />
    </div>
  );
}

export function SampleAnswer() {
  return (
    <div className="flex flex-col gap-3">
      <p className="self-end rounded-2xl rounded-br-sm bg-brand px-4 py-3 font-medium text-on-brand shadow-lg">
        Which of my jobs use Kafka?
      </p>
      <div className={`${card} shadow-lg`}>
        <p>Two of your saved jobs mention Kafka:</p>
        <ul className="mt-2 list-disc pl-5">
          <li>
            <strong>NovaPay</strong>, to stream payment events.
            <Citation number={1} />
          </li>
          <li>
            <strong>Lumen Robotics</strong>, to move sensor data.
            <Citation number={2} />
          </li>
        </ul>
      </div>
      <div className="flex flex-col gap-3 sm:flex-row">
        <Source number={1} company="NovaPay" section="What you'll do" />
        <Source number={2} company="Lumen Robotics" section="Requirements" />
      </div>
    </div>
  );
}

export function SampleApplications() {
  return (
    <div className={card}>
      <dl className="grid grid-cols-3 gap-2">
        {STATUSES.map((status) => (
          <div key={status} className="rounded-xl bg-panel p-3">
            <dt className="flex items-center gap-1.5 text-xs text-muted sm:text-sm">
              <span
                className={`size-2 shrink-0 rounded-full ${STATUS_DOTS[status]}`}
              />
              {statusLabel(status)}
            </dt>
            <dd className="mt-1 font-serif text-3xl">{COUNTS[status]}</dd>
          </div>
        ))}
      </dl>
      <ul className="mt-3 divide-y">
        {APPLICATIONS.map((application) => (
          <li
            key={application.company}
            className="flex items-center gap-3 py-3 last:pb-0"
          >
            <CompanyTile name={application.company} />
            <div className="flex-1 text-sm">
              <p className="font-medium">{application.company}</p>
              <p className="text-muted">{application.title}</p>
            </div>
            <StatusBadge status={application.status} />
          </li>
        ))}
      </ul>
    </div>
  );
}

export function SampleResume() {
  return (
    <div className={card}>
      <p className="font-medium">SWE resume</p>
      <p className="text-sm text-muted">alex-rivera-swe.pdf</p>
      <p className="mt-5 font-serif text-2xl">Alex Rivera</p>
      <p className="text-sm text-muted">Berkeley, CA · alex@example.com</p>
      <ul className="mt-4 flex flex-wrap gap-2">
        {SKILLS.map((skill) => (
          <li
            key={skill}
            className="rounded-full bg-gray px-3 py-1 text-sm text-gray-ink"
          >
            {skill}
          </li>
        ))}
      </ul>
      <div className="mt-5 border-t pt-4 text-sm">
        <p className="font-medium">Software Engineer Intern</p>
        <p className="text-muted">Acme · May 2026 – Aug 2026</p>
      </div>
    </div>
  );
}
