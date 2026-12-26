import type { AskResponse, AskSource } from "@/lib/ask";

// Saved answers for the public demo, written about the sample data next to this file.
// Every source quotes that data word for word.

type SampleSource = Pick<
  AskSource,
  "source_type" | "source_id" | "title" | "section" | "content"
>;

function answered(answer: string, sources: SampleSource[]): AskResponse {
  return {
    answer,
    found: true,
    sources: sources.map((source, index) => ({
      ...source,
      number: index + 1,
      chunk_id: `${source.source_id}-${index + 1}`,
      score: 1,
    })),
  };
}

const ANSWERS: Record<string, AskResponse> = {
  "Which of my jobs use Kafka?": answered(
    "Two of your saved jobs mention Kafka:\n- Netflix uses it to stream viewing events to other teams.[1]\n- Uber asks for interest in Kafka or another streaming system.[2]",
    [
      {
        source_type: "job_posting",
        source_id: "netflix",
        title: "Netflix · Data Platform Intern",
        section: "Overview",
        content:
          "Our platform uses Kafka to stream viewing events to the teams that need them.",
      },
      {
        source_type: "job_posting",
        source_id: "uber",
        title: "Uber · Backend Engineer Intern",
        section: "Requirements",
        content:
          "- Go, Java or Python\n- Interest in Kafka or another streaming system",
      },
    ],
  ),
  "How should I prepare for my Google interviews?": answered(
    "You have two interviews on January 8, one on data structures and one on system design basics. Your notes say to practice graphs and to talk through trade-offs out loud.[1]\n\nThe posting also asks for a solid grasp of data structures and algorithms.[2] Your notes remind you to ask which team the internship is on.[1]",
    [
      {
        source_type: "application_note",
        source_id: "google",
        title: "Notes · Google · Software Engineer Intern",
        section: null,
        content:
          "Two interviews on January 8: one on data structures, one on system design basics.\nPractice graphs and talking through trade-offs out loud.\nAsk which team the internship is on.",
      },
      {
        source_type: "job_posting",
        source_id: "google",
        title: "Google · Software Engineer Intern",
        section: "Requirements",
        content:
          "- Working toward a degree in a technical field\n- Solid grasp of data structures and algorithms",
      },
    ],
  ),
  "Which of my projects used a database?": answered(
    "Two of them:\n- Course Planner stored courses and prerequisites in PostgreSQL.[1]\n- Bus Delay Predictor loaded 4 million rows into SQLite.[2]",
    [
      {
        source_type: "resume",
        source_id: "swe",
        title: "Resume · SWE resume",
        section: "Project · Course Planner",
        content:
          "Course Planner\n- Built a web app that plans four years of classes, used by 200 students\n- Stored courses and prerequisites in PostgreSQL and checked them with one recursive query",
      },
      {
        source_type: "resume",
        source_id: "swe",
        title: "Resume · SWE resume",
        section: "Project · Bus Delay Predictor",
        content:
          "Bus Delay Predictor\n- Predicted bus delays from a year of public transit data with scikit-learn\n- Loaded 4 million rows into SQLite and cut the average error to 90 seconds",
      },
    ],
  ),
  // Nothing in the sample data answers this, so the demo also shows what happens then.
  "Do any of my jobs offer housing?": {
    answer: "I couldn't find that in your saved postings, notes or resumes.",
    found: false,
    sources: [],
  },
};

export const DEMO_QUESTIONS = Object.keys(ANSWERS);

export function demoAnswer(question: string): AskResponse | undefined {
  // Object.hasOwn: "constructor" and the like are on every object, but aren't questions.
  return Object.hasOwn(ANSWERS, question) ? ANSWERS[question] : undefined;
}
