"""Index every posting, resume and note that isn't indexed yet.

    uv run python -m app.reindex

Fixes documents whose embedding failed, fills in sources saved before the knowledge
base existed (the backfill), and re-embeds everything after an embedding model
change. Anything already up to date is skipped without an API call, so it's safe
to run again at any time.
"""

import logging
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.knowledge import indexing
from app.knowledge.embeddings import Embedder, embedder
from app.models import Application, JobPosting, Resume


def reindex_all(session: Session, embedder: Embedder) -> Counter[str]:
    """Index every source and count the results ("indexed": 3, "unchanged": 40, ...)."""
    # Load each list first: indexing commits as it goes.
    postings = list(session.scalars(select(JobPosting).where(JobPosting.description.is_not(None))))
    resumes = list(session.scalars(select(Resume).where(Resume.uploaded_at.is_not(None))))
    applications = list(session.scalars(select(Application).where(Application.notes.is_not(None))))

    results: Counter[str] = Counter()
    for posting in postings:
        results[indexing.index_posting(session, embedder, posting)] += 1
    for resume in resumes:
        results[indexing.index_resume(session, embedder, resume)] += 1
    for application in applications:
        results[indexing.index_application_notes(session, embedder, application)] += 1

    return results


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as session:
        results = reindex_all(session, embedder)
    for result, count in sorted(results.items()):
        print(f"{result}: {count}")
    if results["failed"] > 0:
        raise SystemExit("Some documents failed to index. Check the log above and run again.")


if __name__ == "__main__":
    main()
