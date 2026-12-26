import { RecentCard, ResumesCard, StatusCard } from "@/app/home/cards";
import { QuestionLinks } from "@/app/home/question-links";
import { DEMO_QUESTIONS } from "@/lib/demo/answers";
import { demoCounts, demoRecent } from "@/lib/demo/applications";
import { DEMO_RESUMES } from "@/lib/demo/resumes";
import { DEMO } from "@/lib/nav";

export default function DemoHomePage() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-10">
      <h1 className="text-4xl">Welcome back, Alex</h1>
      <div>
        <p className="mb-3 text-muted">Ask about your job search:</p>
        <QuestionLinks questions={DEMO_QUESTIONS} base={DEMO} />
      </div>
      <StatusCard counts={demoCounts()} base={DEMO} />
      <div className="grid items-start gap-6 lg:grid-cols-[5fr_3fr]">
        <RecentCard applications={demoRecent(4)} base={DEMO} />
        <ResumesCard resumes={DEMO_RESUMES} base={DEMO} />
      </div>
    </main>
  );
}
