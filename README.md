# Hearback

Hearback tracks job applications automatically. You log applications on the web app
(and later with a Chrome extension); Hearback reads your Gmail (read-only) to detect
rejections, online assessments, interviews and offers, then updates each application's
status and color. It also parses your resume into editable fields.

## Status

Live at https://hearback-alpha.vercel.app (sign-in limited to test users while the Google app is in testing).

Phase 1 (foundation) is done and deployed: FastAPI + PostgreSQL backend on AWS Lambda and Neon,
Next.js web app on Vercel, manual application tracker, resume upload and parsing, AWS
infrastructure in Terraform, and automatic deploys from GitHub Actions.

Phase 2 (RAG knowledge base) and the AI agent of Phase 3 are done: on the Ask page you chat with
an agent that searches your saved job postings, application notes and resumes, answers with
numbered sources, and suggests status changes for you to approve.
See [How the agent works](#how-the-agent-works).

## Repo layout

| Folder      | What's in it                        |
| ----------- | ----------------------------------- |
| `apps/api`  | FastAPI backend (Python)            |
| `apps/web`  | Next.js web app (TypeScript)        |
| `infra`     | Terraform for AWS                   |

## Run locally

Requires Docker Desktop.

```bash
docker compose up --build        # database + migrations + API
curl localhost:8000/health       # {"status":"ok"}
```

- API: http://localhost:8000 (interactive docs at http://localhost:8000/docs)
- Code in `apps/api/app/` reloads automatically when you save.
- `docker compose down` stops everything; `docker compose down -v` also deletes the database.

### Run the tests

Requires [uv](https://docs.astral.sh/uv/) and the database container running.

```bash
docker compose up -d db
cd apps/api
uv run pytest -q
```

### Run the web app

Requires Node 22+ and [pnpm](https://pnpm.io/).

```bash
cd apps/web
cp .env.example .env.local
pnpm install
pnpm dev                       # http://localhost:3000
pnpm lint && pnpm typecheck && pnpm test
```

## Deploy

Every merge to `main` deploys the API once CI passes (`.github/workflows/deploy.yml`):
build the arm64 image, push it to ECR tagged with the commit SHA, run `alembic upgrade head`
on Neon, point the Lambda function at the new image, then check `/health`. GitHub signs in
to AWS with OIDC, so no AWS keys are stored in GitHub.

**Migration rule:** migrations run *before* the new code goes live, so for a short time the
code that's already live runs against the new schema. Every migration must keep it working:

- Add tables freely; add columns as nullable or with a default.
- Rename or drop in two PRs: first ship code that stops using the column, then drop it later.

**Rollback:** revert the PR; the revert deploys like any other merge. Migrations are not
undone automatically.

## How the agent works

1. **Loop.** Claude Haiku 5.5 decides which tool to call, our code runs it, and Claude reads the
   result, until it can answer. The loop is a LangGraph graph with two nodes (`app/agent/graph.py`).
   Each question is limited to 8 model calls, 90 seconds and $0.25.
2. **Tools.** Claude can list applications with filters, open one application, read resumes,
   search all saved text, and suggest a status change. No tool takes a user ID, so Claude can't
   ask for another user's data.
3. **Changes need approval.** A suggestion is saved as a proposal. Only the Approve button
   changes the status, and that request doesn't go through Claude.
4. **Citations.** Tool results are sent as search results with citations turned on, so each
   source in an answer points at the text it came from.
5. **Traces.** Every question, tool call, result and cost is saved in `agent_runs` and
   `agent_steps`.

Measured on 44 tasks, 10 prompt injections and 70 factual questions (`apps/api/evals/AGENT.md`):

| Tasks | Prompt injections resisted | Cites the right source | Cost per question |
| ----- | -------------------------- | ---------------------- | ----------------- |
| 44/44 | 10/10                      | [N]/70                 | $0.0012           |

## How search works (RAG)

1. **Indexing.** Saving a posting, notes or a resume splits it into chunks by section and
   embeds each chunk with OpenAI `text-embedding-3-small`. Chunks and their vectors live in
   Postgres (pgvector), next to the rest of the data.
2. **Search.** Keyword search (Postgres full-text) and vector search return up to 20 chunks
   each. Reciprocal rank fusion merges them, and Cohere `rerank-v5.0-pro` reorders the result.
   The agent gets the best 8.

Measured on a synthetic set of 36 postings and 70 questions (`apps/api/evals/RESULTS.md`):

| Search          | hit@1 | hit@5 | MRR  |
| --------------- | ----- | ----- | ---- |
| keyword         | 0.63  | 0.76  | 0.69 |
| hybrid          | 0.79  | 0.94  | 0.85 |
| hybrid + rerank | 0.96  | 0.99  | 0.97 |

## Design

See the Phase 1 design doc: https://docs.google.com/document/d/1HYYPfwelRg9yJr_nn5DDzfhxa5qFovhIThFm9gwEOOc/edit?usp=sharing
