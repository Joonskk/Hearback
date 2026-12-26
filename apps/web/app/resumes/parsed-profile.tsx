import type { ReactNode } from "react";

import { textLink } from "@/components/styles";
import {
  type DateRange,
  formatDateRange,
  formatMonthYear,
  type ResumeHeader,
  type ResumeProfile,
  toHref,
} from "@/lib/resumes";

/** Everything Claude pulled out of the resume. Empty sections are left out. */
export function ParsedProfile({ profile }: { profile: ResumeProfile }) {
  return (
    <div className="flex flex-col gap-6">
      <Contact header={profile.header} />

      {profile.skills.length > 0 && (
        <Section title="Skills">
          <ul className="flex flex-wrap gap-2">
            {profile.skills.map((skill) => (
              <li
                key={skill}
                className="rounded-full bg-gray px-3 py-1 text-sm text-gray-ink"
              >
                {skill}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {profile.experience.length > 0 && (
        <Section title="Experience">
          {profile.experience.map((job, index) => (
            <Entry
              key={index}
              title={job.title}
              subtitle={[job.company, job.location]}
              range={job}
              bullets={job.bullets}
            />
          ))}
        </Section>
      )}

      {profile.projects.length > 0 && (
        <Section title="Projects">
          {profile.projects.map((project, index) => (
            <Entry
              key={index}
              title={project.name}
              link={project.link}
              range={project}
              bullets={project.bullets}
            />
          ))}
        </Section>
      )}

      {profile.activities.length > 0 && (
        <Section title="Leadership & activities">
          {profile.activities.map((activity, index) => (
            <Entry
              key={index}
              title={activity.role}
              subtitle={[activity.organization, activity.location]}
              range={activity}
              bullets={activity.bullets}
            />
          ))}
        </Section>
      )}

      {profile.education.length > 0 && (
        <Section title="Education">
          {profile.education.map((school, index) => (
            <Entry
              key={index}
              title={school.school}
              subtitle={[
                [school.degree, school.major]
                  .filter((part) => part !== null)
                  .join(" in "),
                school.gpa === null ? null : `GPA ${school.gpa}`,
              ]}
              range={school}
              bullets={
                school.coursework.length > 0
                  ? [`Coursework: ${school.coursework.join(", ")}`]
                  : []
              }
            />
          ))}
        </Section>
      )}

      {profile.awards.length > 0 && (
        <Section title="Awards & honors">
          <ul className="flex flex-col gap-1 text-sm">
            {profile.awards.map((award, index) => (
              <li key={index}>
                <span className="font-medium">{award.title}</span>
                {joinParts([
                  award.issuer,
                  formatMonthYear(award.month, award.year),
                ])}
                {award.description !== null && (
                  <p className="text-muted">{award.description}</p>
                )}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {profile.certifications.length > 0 && (
        <Section title="Certifications">
          <ul className="list-disc pl-5 text-sm">
            {profile.certifications.map((certification) => (
              <li key={certification}>{certification}</li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
}

function Contact({ header }: { header: ResumeHeader }) {
  const name = [header.name_prefix, header.name, header.name_suffix]
    .filter((part) => part !== null)
    .join(" ");
  const links = [
    header.linkedin_url,
    header.github_url,
    header.portfolio_url,
    ...header.other_urls,
  ].filter((link) => link !== null);

  return (
    <div className="flex flex-col gap-1">
      {name !== "" && <p className="font-serif text-3xl">{name}</p>}
      <p className="text-sm text-muted">
        {[header.email, header.phone, header.location]
          .filter((part) => part !== null)
          .join(" · ")}
      </p>
      {links.length > 0 && (
        <p className="flex flex-wrap gap-x-4 text-sm">
          {links.map((link) => (
            <a
              key={link}
              href={toHref(link)}
              target="_blank"
              rel="noreferrer"
              className={`break-all ${textLink}`}
            >
              {link}
            </a>
          ))}
        </p>
      )}
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-3">
      <h3 className="border-t pt-5 font-serif text-xl">{title}</h3>
      {children}
    </section>
  );
}

/** One job, project, activity or school: title line, details line, dates, bullets. */
function Entry({
  title,
  subtitle = [],
  link = null,
  range,
  bullets,
}: {
  title: string;
  subtitle?: (string | null)[];
  link?: string | null;
  range: DateRange;
  bullets: string[];
}) {
  return (
    <div className="flex flex-col gap-1 text-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <p>
          <span className="font-medium">{title}</span>
          {link !== null && (
            <a
              href={toHref(link)}
              target="_blank"
              rel="noreferrer"
              className={`ml-2 break-all ${textLink}`}
            >
              {link}
            </a>
          )}
        </p>
        <p className="text-muted">{formatDateRange(range)}</p>
      </div>
      {subtitle.some((part) => part !== null && part !== "") && (
        <p className="text-muted">
          {subtitle.filter((part) => part !== null && part !== "").join(" · ")}
        </p>
      )}
      {bullets.length > 0 && (
        <ul className="list-disc pl-5 text-muted">
          {bullets.map((bullet, index) => (
            <li key={index}>{bullet}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** " · issuer · May 2025", skipping the missing parts. */
function joinParts(parts: (string | null)[]): string {
  const present = parts.filter((part) => part !== null);
  return present.length === 0 ? "" : ` · ${present.join(" · ")}`;
}
