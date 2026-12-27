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

Phase 2 (RAG knowledge base) is done: on the Ask page you ask questions about your saved
job postings, application notes and resumes, and get a short answer with numbered sources.
See [How Ask works](#how-ask-works-rag).

Next: Phase 3, an AI agent that uses these tools.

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

## How Ask works (RAG)

1. **Indexing.** Saving a posting, notes or a resume splits it into chunks by section and
   embeds each chunk with OpenAI `text-embedding-3-small`. Chunks and their vectors live in
   Postgres (pgvector), next to the rest of the data.
2. **Search.** Two searches run: one over postings and notes, one over resumes, so a resume
   can't crowd out the postings. In each, keyword search (Postgres full-text) and vector
   search return up to 20 chunks. Reciprocal rank fusion merges them, and Cohere
   `rerank-v5.0-pro` reorders the result.
3. **Answer.** Claude Opus 5.5 gets the top 8 job chunks and top 8 resume chunks as search
   results with citations turned on, and answers only from them. When the best reranked
   chunk scores under 0.2, the API answers "not found" without calling Claude.

Measured on a synthetic set of 36 postings and 80 questions (`apps/api/evals/`):

| Search          | hit@1 | hit@5 | MRR  |
| --------------- | ----- | ----- | ---- |
| keyword         | 0.63  | 0.76  | 0.69 |
| hybrid          | 0.79  | 0.94  | 0.85 |
| hybrid + rerank | 0.96  | 0.99  | 0.97 |

Answers cite the right chunk on 70 of 70 answerable questions and say "not found" on 10 of
10 unanswerable ones, for about $0.018 per question. Each user can ask 30 questions a day.

## Design

See the Phase 1 design doc: https://docs.google.com/document/d/1HYYPfwelRg9yJr_nn5DDzfhxa5qFovhIThFm9gwEOOc/edit?usp=sharing
