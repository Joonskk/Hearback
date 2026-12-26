import type { ResumeDetail, ResumeProfile } from "@/lib/resumes";

// Made-up resumes for the public demo.

const HEADER: ResumeProfile["header"] = {
  name: "Alex Rivera",
  name_prefix: null,
  name_suffix: null,
  email: "alex@example.com",
  phone: null,
  location: "Berkeley, CA",
  linkedin_url: null,
  github_url: null,
  portfolio_url: null,
  other_urls: [],
};

const EDUCATION: ResumeProfile["education"] = [
  {
    school: "State University",
    degree: "BA",
    major: "Statistics",
    gpa: "3.8",
    coursework: ["Algorithms", "Databases", "Machine Learning"],
    start_month: 8,
    start_year: 2024,
    end_month: 5,
    end_year: 2028,
  },
];

const COURSE_PLANNER: ResumeProfile["projects"][number] = {
  name: "Course Planner",
  link: null,
  start_month: 1,
  start_year: 2026,
  end_month: 4,
  end_year: 2026,
  is_current: false,
  bullets: [
    "Built a web app that plans four years of classes, used by 200 students",
    "Stored courses and prerequisites in PostgreSQL and checked them with one recursive query",
  ],
};

const TRANSIT: ResumeProfile["projects"][number] = {
  name: "Bus Delay Predictor",
  link: null,
  start_month: 9,
  start_year: 2025,
  end_month: 12,
  end_year: 2025,
  is_current: false,
  bullets: [
    "Predicted bus delays from a year of public transit data with scikit-learn",
    "Loaded 4 million rows into SQLite and cut the average error to 90 seconds",
  ],
};

export const DEMO_RESUMES: ResumeDetail[] = [
  {
    id: "swe",
    name: "SWE resume",
    filename: "alex-rivera-swe.pdf",
    content_type: "application/pdf",
    size_bytes: 90_000,
    parse_status: "parsed",
    parse_error: null,
    uploaded_at: "2026-12-07T00:00:00Z",
    created_at: "2026-12-07T00:00:00Z",
    parsed_profile: {
      is_resume: true,
      header: HEADER,
      education: EDUCATION,
      experience: [
        {
          title: "Software Engineer Intern",
          company: "Acme",
          location: "Remote",
          start_month: 5,
          start_year: 2026,
          end_month: 8,
          end_year: 2026,
          is_current: false,
          bullets: [
            "Built an internal dashboard in Next.js used by 40 people",
            "Made the slowest API endpoint 35% faster by adding a cache",
          ],
        },
      ],
      projects: [COURSE_PLANNER, TRANSIT],
      activities: [
        {
          role: "Workshop Lead",
          organization: "Computer Science Club",
          location: null,
          start_month: 9,
          start_year: 2025,
          end_month: null,
          end_year: null,
          is_current: true,
          bullets: ["Teach a weekly Git and Python workshop for 30 students"],
        },
      ],
      awards: [],
      skills: ["Python", "TypeScript", "React", "PostgreSQL", "Docker", "AWS"],
      certifications: [],
    },
  },
  {
    id: "data",
    name: "Data resume",
    filename: "alex-rivera-data.pdf",
    content_type: "application/pdf",
    size_bytes: 84_000,
    parse_status: "parsed",
    parse_error: null,
    uploaded_at: "2026-11-28T00:00:00Z",
    created_at: "2026-11-28T00:00:00Z",
    parsed_profile: {
      is_resume: true,
      header: HEADER,
      education: EDUCATION,
      experience: [
        {
          title: "Research Assistant",
          company: "State University",
          location: "Berkeley, CA",
          start_month: 9,
          start_year: 2025,
          end_month: 5,
          end_year: 2026,
          is_current: false,
          bullets: [
            "Cleaned survey data from 5,000 people with pandas",
            "Wrote the charts for a paper on commuting",
          ],
        },
      ],
      projects: [TRANSIT],
      activities: [],
      awards: [],
      skills: ["Python", "SQL", "pandas", "scikit-learn", "R", "Tableau"],
      certifications: [],
    },
  },
];
