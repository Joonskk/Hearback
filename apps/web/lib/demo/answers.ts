import type { AgentResponse, Block, Source, Step } from "@/lib/agent";
import { demoApplication, demoApplications } from "@/lib/demo/applications";

// Saved answers for the public demo, written about the sample data next to this file.
// Every source quotes that data word for word.

function answered(
  answer: string,
  steps: Step[],
  sources: Source[],
  blocks: Block[] = [],
): AgentResponse {
  return {
    conversation_id: "demo",
    answer,
    steps,
    sources,
    blocks,
    stopped_early: false,
  };
}

function search(query: string): Step {
  return { tool: "search_knowledge", arguments: { query } };
}

const INTERVIEWS = demoApplications("interview");
const META = demoApplication("meta");

const ANSWERS: Record<string, AgentResponse> = {
  "Show me every job I'm interviewing for": answered(
    "You're interviewing for 2 jobs. Both have a next step in early January: a pair-programming session at Stripe on January 6,[1] and two interviews at Google on January 8.[2]",
    [
      {
        tool: "list_applications",
        arguments: { status: "interview", show_to_user: true },
      },
      { tool: "get_application", arguments: {} },
      { tool: "get_application", arguments: {} },
    ],
    [
      {
        source: "application_note:stripe",
        title: "Notes · Stripe · Software Engineer Intern",
        text: "Next: a pair-programming session on January 6, in my own editor.",
      },
      {
        source: "application_note:google",
        title: "Notes · Google · Software Engineer Intern",
        text: "Two interviews on January 8: one on data structures, one on system design basics.",
      },
    ],
    [
      {
        type: "job_list",
        filters: { status: "interview" },
        oldest_first: false,
        total: INTERVIEWS.length,
        items: INTERVIEWS,
        next_cursor: null,
      },
    ],
  ),
  "Meta invited me to an interview!": answered(
    "Congratulations! Your Machine Learning Engineer Intern application at Meta is still at assessment. I've suggested changing it to interview. Press Approve below to save it.",
    [
      { tool: "list_applications", arguments: { company: "Meta" } },
      { tool: "propose_status_change", arguments: {} },
    ],
    [],
    META === undefined
      ? []
      : [
          {
            type: "status_proposal",
            id: "demo",
            application: META,
            from_status: "assessment",
            to_status: "interview",
            decision: null,
          },
        ],
  ),
  "Which of my jobs use Kafka?": answered(
    "Two of your saved jobs mention Kafka:\n- Netflix uses it to stream viewing events to other teams.[1]\n- Uber asks for interest in Kafka or another streaming system.[2]",
    [
      { tool: "list_applications", arguments: { mentions: "Kafka" } },
      { tool: "search_knowledge", arguments: { query: "Kafka" } },
    ],
    [
      {
        source: "job_posting:netflix",
        title: "Netflix · Data Platform Intern · Overview",
        text: "Our platform uses Kafka to stream viewing events to the teams that need them.",
      },
      {
        source: "job_posting:uber",
        title: "Uber · Backend Engineer Intern · Requirements",
        text: "- Go, Java or Python\n- Interest in Kafka or another streaming system",
      },
    ],
  ),
  "How should I prepare for my Google interviews?": answered(
    "You have two interviews on January 8, one on data structures and one on system design basics. Your notes say to practice graphs and to talk through trade-offs out loud.[1]\n\nThe posting also asks for a solid grasp of data structures and algorithms.[2] Your notes remind you to ask which team the internship is on.[1]",
    [
      { tool: "list_applications", arguments: { company: "Google" } },
      { tool: "get_application", arguments: {} },
    ],
    [
      {
        source: "application_note:google",
        title: "Notes · Google · Software Engineer Intern",
        text: "Two interviews on January 8: one on data structures, one on system design basics.\nPractice graphs and talking through trade-offs out loud.\nAsk which team the internship is on.",
      },
      {
        source: "job_posting:google",
        title: "Google · Software Engineer Intern · Requirements",
        text: "- Working toward a degree in a technical field\n- Solid grasp of data structures and algorithms",
      },
    ],
  ),
  "Which of my projects used a database?": answered(
    "Two of them:\n- Course Planner stored courses and prerequisites in PostgreSQL.[1]\n- Bus Delay Predictor loaded 4 million rows into SQLite.[2]",
    [{ tool: "get_resume", arguments: {} }],
    [
      {
        source: "resume:swe",
        title: "Resume · SWE resume · Project · Course Planner",
        text: "Course Planner\n- Built a web app that plans four years of classes, used by 200 students\n- Stored courses and prerequisites in PostgreSQL and checked them with one recursive query",
      },
      {
        source: "resume:swe",
        title: "Resume · SWE resume · Project · Bus Delay Predictor",
        text: "Bus Delay Predictor\n- Predicted bus delays from a year of public transit data with scikit-learn\n- Loaded 4 million rows into SQLite and cut the average error to 90 seconds",
      },
    ],
  ),
  // Nothing in the sample data answers this, so the demo also shows what happens then.
  "Do any of my jobs offer housing?": answered(
    "I couldn't find that in your saved postings, notes or resumes.",
    [search("housing or relocation stipend")],
    [],
  ),
};

export const DEMO_QUESTIONS = Object.keys(ANSWERS);

export function demoAnswer(question: string): AgentResponse | undefined {
  // Object.hasOwn: "constructor" and the like are on every object, but aren't questions.
  return Object.hasOwn(ANSWERS, question) ? ANSWERS[question] : undefined;
}
