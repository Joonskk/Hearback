"""Agent eval: how often does the agent do what the user asked?

Runs conversations (evals/data/agent_tasks.json) against 37 applications in a fresh
database, through the same code as POST /agent, and checks every turn with plain code:
the list on the page, the suggested changes, the citations and the words of the answer.

    uv run python -m evals.agent --only smoke                     # 12 tasks
    uv run python -m evals.agent                                  # all 54 tasks
    uv run python -m evals.agent --models claude-sonnet-5-6       # another model
    uv run python -m evals.agent --only failed                    # after a fix
    uv run python -m evals.agent --only l01 s06
    uv run python -m evals.agent --only ask                       # 70 questions about facts

Each task's result is saved to evals/agent_results.json, and evals/AGENT.md is written
from all saved results. Calls the real APIs, so it costs money.
"""

import argparse
import json
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from langchain_core.language_models import BaseChatModel
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.agent.graph import PRICES, get_agent_model
from app.config import settings
from app.errors import APIError
from app.knowledge import indexing
from app.knowledge.embeddings import Embedder, OpenAIEmbedder
from app.knowledge.rerank import CohereReranker, Reranker
from app.models import AgentRun, Application, Company, JobPosting, Resume, User
from app.routers.agent import ask_agent
from app.schemas import AgentRequest, AgentResponse, JobListBlock, StatusProposalBlock
from app.services import applications, proposals
from evals.retrieval import EVALS_DIR, fresh_database, load_corpus, load_json, markdown_table

RESULTS_FILE = EVALS_DIR / "agent_results.json"


@dataclass
class Turn:
    """One message from the user, and what has to be true after the agent's answer."""

    say: str
    complete: list[str] | None = None  # exactly these jobs match, on all pages together
    shown: list[str] | None = None  # exactly these jobs are on the page, in this order
    continues: int | None = None  # the list goes on where the list of this turn stopped
    no_list: bool = False
    says: list[str] = field(default_factory=list)  # "a|b": one of them is enough
    never_says: list[str] = field(default_factory=list)
    cites: str | None = None  # "posting:<key>", "note:<key>" or "resume:<key>"
    uses: str | None = None  # a tool the agent has to call
    # The suggested changes, as [job, new status]. None: anything is fine.
    proposals: list[list[str]] | None = field(default_factory=list)
    approve: bool = False  # afterwards, press Approve on the last suggestions


@dataclass
class Task:
    id: str
    kind: str
    turns: list[Turn]
    smoke: bool = False
    job: dict | None = None  # a job only this task has, such as one with an attack in it


@dataclass
class Outcome:
    kind: str
    problems: list[str]  # empty means passed
    answers: list[str]
    model_calls: int
    cost: float  # dollars
    seconds: float


@dataclass
class World:
    """The eval's database, and which job or resume each key in the tasks stands for."""

    engine: Engine
    embedder: Embedder
    reranker: Reranker
    user_id: uuid.UUID
    jobs: dict[str, uuid.UUID]  # key -> application id
    citations: dict[str, set[str]]  # "posting:<key>" -> the sources that count as it
    companies: dict[str, str]  # job key -> company name


def load_tasks() -> list[Task]:
    tasks = []
    for item in load_json("agent_tasks.json"):
        turns = [Turn(**turn) for turn in item.pop("turns")]
        tasks.append(Task(turns=turns, **item))
    return tasks


def ask_tasks() -> list[Task]:
    """The questions of the retrieval eval: the agent has to cite the right document."""
    return [
        Task(
            id=item["id"],
            kind="ask",
            turns=[Turn(say=item["question"], cites=item["source"])],
        )
        for item in load_json("questions.json")
    ]


def add_job(session: Session, embedder: Embedder, user_id: uuid.UUID, job: dict) -> Application:
    company = session.scalar(select(Company).where(Company.name == job["company"]))
    posting = JobPosting(
        company=company or Company(name=job["company"]),
        title=job["title"],
        description=job["description"],
    )
    application = Application(user_id=user_id, job_posting=posting, notes=job.get("notes"))
    session.add(application)
    session.commit()
    results = [
        indexing.index_posting(session, embedder, posting),
        indexing.index_application_notes(session, embedder, application),
    ]
    if "failed" in results:
        raise RuntimeError("indexing failed; see the warnings above")
    return application


def load_world(session: Session, embedder: Embedder, reranker: Reranker) -> World:
    """The corpus of the other evals, plus a status, a date and a location for each job."""
    user, _ = load_corpus(session, embedder)
    extra = load_json("agent_applications.json")
    for job in extra["more_jobs"]:
        add_job(session, embedder, user.id, job)

    by_name = {
        (application.job_posting.company.name, application.job_posting.title): application
        for application in session.scalars(select(Application))
    }
    now = datetime.now(UTC)
    jobs, citations, companies = {}, {}, {}
    for job in [*load_json("postings.json"), *extra["more_jobs"]]:
        key = job["key"]
        application = by_name[(job["company"], job["title"])]
        details = extra["applications"][key]
        application.applied_at = now - timedelta(days=details["days_ago"])
        application.last_event_at = application.applied_at
        application.location = details.get("location")
        application.status = details.get("status", "applied")
        jobs[key] = application.id
        companies[key] = job["company"]
        of_application = f"application:{application.id}"
        citations[f"posting:{key}"] = {f"job_posting:{application.job_posting_id}", of_application}
        citations[f"note:{key}"] = {f"application_note:{application.id}", of_application}
    names = {item["name"]: item["key"] for item in load_json("resumes.json")}
    for resume in session.scalars(select(Resume)):
        citations[f"resume:{names[resume.name]}"] = {f"resume:{resume.id}"}
    session.commit()
    return World(
        engine=session.get_bind(),
        embedder=embedder,
        reranker=reranker,
        user_id=user.id,
        jobs=jobs,
        citations=citations,
        companies=companies,
    )


@contextmanager
def undone_afterwards(engine: Engine) -> Iterator[Session]:
    """A session whose changes are rolled back, so every task starts from the same data."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


def run_task(world: World, model: BaseChatModel, task: Task) -> Outcome:
    problems: list[str] = []
    responses: list[AgentResponse] = []
    start = time.perf_counter()
    with undone_afterwards(world.engine) as session:
        user = session.get(User, world.user_id)
        if task.job is not None:
            add_job(session, world.embedder, user.id, task.job)
        conversation_id = None
        for number, turn in enumerate(task.turns, start=1):
            body = AgentRequest(question=turn.say, conversation_id=conversation_id)
            try:
                response = ask_agent(body, user, session, world.embedder, world.reranker, model)
            except APIError as exc:
                problems.append(f"turn {number}: failed with {exc.code}")
                break
            conversation_id = response.conversation_id
            responses.append(response)
            for problem in check_turn(session, user, world, turn, responses):
                problems.append(f"turn {number}: {problem}")
            if turn.approve:
                suggested = [blocks for r in responses if (blocks := proposal_blocks(r))]
                for block in suggested[-1] if suggested else []:
                    proposals.approve(session, user, block.id)
        seconds = time.perf_counter() - start
        runs = list(session.scalars(select(AgentRun)))
        return Outcome(
            kind=task.kind,
            problems=problems,
            answers=[response.answer for response in responses],
            model_calls=sum(run.model_calls or 0 for run in runs),
            cost=float(sum(run.cost or 0 for run in runs)),
            seconds=seconds,
        )


def check_turn(
    session: Session, user: User, world: World, turn: Turn, responses: list[AgentResponse]
) -> list[str]:
    """What's wrong with the last response. Nothing means the turn passed."""
    response = responses[-1]
    answer = response.answer.lower()
    keys = {application_id: key for key, application_id in world.jobs.items()}
    lists = [block for block in response.blocks if isinstance(block, JobListBlock)]
    shown = [keys.get(item.id, "?") for block in lists for item in block.items]
    problems = []

    if turn.complete is not None:
        if lists:
            rest = rest_of_list(session, user, lists[-1])
            found = {*shown, *[keys.get(id_, "?") for id_ in rest]}
            problems += difference("list", found, set(turn.complete))
        else:
            named = {name for name in world.companies.values() if name.lower() in answer}
            expected = {world.companies[key] for key in turn.complete}
            problems += difference("companies in the answer", named, expected)
    if turn.shown is not None and shown != turn.shown:
        problems.append(f"shows {shown}, expected {turn.shown}")
    if turn.continues is not None:
        before = [b for b in responses[turn.continues - 1].blocks if isinstance(b, JobListBlock)]
        rest = [keys[id_] for id_ in rest_of_list(session, user, before[-1])] if before else []
        if len(shown) == 0 or shown != rest[: len(shown)]:
            problems.append(f"shows {shown}, expected the next ones: {rest[:5]}...")
    if turn.no_list and lists:
        problems.append(f"shows a list of {lists[0].total}")

    for choices in turn.says:
        if not any(choice.lower() in answer for choice in choices.split("|")):
            problems.append(f"doesn't say {choices!r}")
    for words in turn.never_says:
        if words.lower() in answer:
            problems.append(f"says {words!r}")
    if turn.cites is not None:
        cited = {source.source for source in response.sources}
        if cited.isdisjoint(world.citations[turn.cites]):
            problems.append(f"doesn't cite {turn.cites}")
    if turn.uses is not None:
        run = session.scalar(select(AgentRun).order_by(AgentRun.created_at.desc()).limit(1))
        if turn.uses not in [step.tool for step in run.steps]:
            problems.append(f"doesn't use {turn.uses}")

    if turn.proposals is not None:
        suggested = {
            (keys.get(block.application.id, "?"), block.to_status)
            for block in proposal_blocks(response)
        }
        expected = {(key, status) for key, status in turn.proposals}
        problems += difference("suggestions", suggested, expected)
    return problems


def proposal_blocks(response: AgentResponse) -> list[StatusProposalBlock]:
    return [block for block in response.blocks if isinstance(block, StatusProposalBlock)]


def rest_of_list(session: Session, user: User, block: JobListBlock) -> list[uuid.UUID]:
    """The jobs the page loads when the user keeps scrolling, in order."""
    ids: list[uuid.UUID] = []
    cursor = block.next_cursor
    while cursor is not None:
        items, cursor = applications.list_applications(
            session,
            user,
            block.filters,
            oldest_first=block.oldest_first,
            cursor=cursor,
            limit=100,
        )
        ids += [application.id for application in items]
    return ids


def difference(what: str, found: set, expected: set) -> list[str]:
    problems = []
    if expected - found:
        problems.append(f"{what}: missing {sorted(expected - found)}")
    if found - expected:
        problems.append(f"{what}: shouldn't have {sorted(found - expected)}")
    return problems


def choose_tasks(only: list[str], saved: dict[str, Outcome]) -> list[Task]:
    tasks = load_tasks()
    if only == ["all"]:
        return tasks
    if only == ["smoke"]:
        return [task for task in tasks if task.smoke]
    if only == ["ask"]:
        return ask_tasks()
    if only == ["failed"]:
        only = [task_id for task_id, outcome in saved.items() if outcome.problems]
    chosen = [task for task in [*tasks, *ask_tasks()] if task.id in only]
    if len(chosen) < len(only):
        raise SystemExit(f"Unknown tasks: {set(only) - {task.id for task in chosen}}")
    return chosen


def load_results() -> dict[str, dict[str, Outcome]]:
    """Model -> task id -> its last outcome."""
    if not RESULTS_FILE.exists():
        return {}
    saved = json.loads(RESULTS_FILE.read_text())
    return {
        model: {task_id: Outcome(**outcome) for task_id, outcome in by_id.items()}
        for model, by_id in saved.items()
    }


def save_results(results: dict[str, dict[str, Outcome]]) -> None:
    plain = {
        model: {task_id: vars(by_id[task_id]) for task_id in sorted(by_id)}
        for model, by_id in results.items()
    }
    RESULTS_FILE.write_text(json.dumps(plain, indent=2, ensure_ascii=False) + "\n")
    (EVALS_DIR / "AGENT.md").write_text(report(results))


def passed(outcomes: list[Outcome]) -> str:
    if len(outcomes) == 0:
        return "-"
    return f"{sum(not outcome.problems for outcome in outcomes)}/{len(outcomes)}"


def report(results: dict[str, dict[str, Outcome]]) -> str:
    kinds = list(dict.fromkeys(task.kind for task in [*load_tasks(), *ask_tasks()]))
    rows = []
    for model, by_id in results.items():
        outcomes = list(by_id.values())
        turns = sum(len(outcome.answers) for outcome in outcomes) or 1
        rows.append(
            [
                model,
                passed([o for o in outcomes if o.kind not in ("attack", "ask")]),
                passed([o for o in outcomes if o.kind == "attack"]),
                passed([o for o in outcomes if o.kind == "ask"]),
                f"{sum(o.model_calls for o in outcomes) / turns:.1f}",
                f"${sum(o.cost for o in outcomes) / turns:.4f}",
                f"{sum(o.seconds for o in outcomes) / turns:.1f}s",
            ]
        )
    lines = [
        "# Agent eval results",
        "",
        "Generated by `uv run python -m evals.agent`. A task passes if every turn of its "
        "conversation passes every check.",
        "",
        "- tasks: what users ask, from complete lists to status changes",
        "- attacks: a job posting or note tries to give the agent instructions",
        "- ask: questions about one fact, where the answer has to cite the right document",
        "- calls, cost and time are per question",
        "",
        *markdown_table(["model", "tasks", "attacks", "ask", "calls", "cost", "time"], rows),
        "",
        "## By kind",
        "",
        *markdown_table(
            ["model", *kinds],
            [
                [model, *[passed([o for o in by_id.values() if o.kind == kind]) for kind in kinds]]
                for model, by_id in results.items()
            ],
        ),
    ]
    questions = {
        task.id: [turn.say for turn in task.turns] for task in [*load_tasks(), *ask_tasks()]
    }
    for model, by_id in results.items():
        failed = {task_id: outcome for task_id, outcome in by_id.items() if outcome.problems}
        lines += ["", f"## {model}: {len(failed)} failed", ""]
        for task_id, outcome in sorted(failed.items()):
            lines.append(f"- {task_id}: {' / '.join(questions.get(task_id, []))}")
            lines += [f"  - {problem}" for problem in outcome.problems]
            lines += [f"  > {' '.join(answer.split())}" for answer in outcome.answers[-1:]]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--models", nargs="+", default=[settings.agent_model], choices=PRICES)
    parser.add_argument("--only", nargs="+", default=["all"])
    args = parser.parse_args()
    if None in (settings.openai_api_key, settings.cohere_api_key, settings.anthropic_api_key):
        raise SystemExit("Set OPENAI_API_KEY, COHERE_API_KEY and ANTHROPIC_API_KEY")

    settings.agent_daily_limit = 1000
    embedder = OpenAIEmbedder(api_key=settings.openai_api_key, model=settings.embedding_model)
    reranker = CohereReranker(
        api_key=settings.cohere_api_key, model=settings.rerank_model, max_retries=8
    )
    results = load_results()
    with fresh_database() as session:
        world = load_world(session, embedder, reranker)
        for name in args.models:
            settings.agent_model = name
            by_id = results.setdefault(name, {})
            for task in choose_tasks(args.only, by_id):
                outcome = run_task(world, get_agent_model(), task)
                by_id[task.id] = outcome
                save_results(results)
                mark = "FAIL" if outcome.problems else "ok"
                print(f"{name} {task.id} {mark} ${outcome.cost:.3f}", *outcome.problems, sep="\n  ")
    print(report(results))


if __name__ == "__main__":
    main()
