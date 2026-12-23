"""Chunkers are plain functions, so these tests need no database."""

from app.knowledge.chunking import (
    MAX_TOKENS,
    TextChunk,
    chunk_note,
    chunk_posting,
    chunk_resume,
    estimate_tokens,
)
from app.schemas import EducationItem, ExperienceItem, ProjectItem, ResumeProfile

POSTING = """About the role
Stripe is looking for a Software Engineer Intern to join the Payments team.

What you'll do:
- Build APIs used by millions of businesses
- Write Go and Ruby services

Requirements
- Experience with Python or Go
- Familiarity with Kafka or another streaming system
"""


def test_posting_is_split_by_heading() -> None:
    chunks = chunk_posting(POSTING)

    assert [chunk.section for chunk in chunks] == [
        "About the role",
        "What you'll do",
        "Requirements",
    ]
    assert chunks[2].content == (
        "- Experience with Python or Go\n- Familiarity with Kafka or another streaming system"
    )


def test_posting_without_headings_is_one_section() -> None:
    chunks = chunk_posting("We build payments.\n\nYou will write code.")

    assert chunks == [TextChunk(content="We build payments.\n\nYou will write code.")]


def test_short_paragraphs_are_packed_together() -> None:
    paragraphs = [f"Paragraph {n} is a short sentence about the job." for n in range(5)]

    chunks = chunk_posting("\n\n".join(paragraphs))

    assert len(chunks) == 1


def test_long_text_becomes_several_chunks_under_the_limit() -> None:
    sentence = "You will design, build and operate services that move money safely. "
    long_paragraph = sentence * 200  # about 3,500 tokens in one paragraph

    chunks = chunk_posting(long_paragraph)

    assert len(chunks) > 5
    assert all(estimate_tokens(chunk.content) <= MAX_TOKENS for chunk in chunks)


def test_long_text_chunks_overlap() -> None:
    sentences = [f"Sentence {n} describes one more duty of the role." for n in range(100)]

    chunks = chunk_posting(" ".join(sentences))

    # The next chunk starts with a sentence that already ended the previous one.
    first_sentence_of_next = chunks[1].content.split(". ")[0] + "."
    assert first_sentence_of_next in chunks[0].content


def test_empty_text_has_no_chunks() -> None:
    assert chunk_posting("") == []
    assert chunk_posting("  \n\n  ") == []
    assert chunk_note("") == []


def test_note_is_one_chunk() -> None:
    chunks = chunk_note("Recruiter said decisions by Feb 1.\nFollow up if no reply.")

    assert chunks == [
        TextChunk(
            content="Recruiter said decisions by Feb 1.\nFollow up if no reply.", section="Notes"
        )
    ]


def make_profile() -> ResumeProfile:
    return ResumeProfile(
        is_resume=True,
        education=[
            EducationItem(
                school="UC Berkeley",
                degree="Bachelor of Arts",
                major="Statistics",
                coursework=["Data Structures", "Probability"],
            )
        ],
        experience=[
            ExperienceItem(
                title="Software Engineering Intern",
                company="Figma",
                location="San Francisco, CA",
                start_month=6,
                start_year=2025,
                end_month=8,
                end_year=2025,
                bullets=["Built a canvas export feature", "Cut export time by 40%"],
            )
        ],
        projects=[
            ProjectItem(name="Wearly", start_year=2025, is_current=True, bullets=["Next.js"])
        ],
        skills=["Python", "Docker"],
        certifications=["AWS Cloud Practitioner"],
    )


def test_resume_has_one_chunk_per_entry() -> None:
    chunks = chunk_resume(make_profile(), extracted_text=None)

    assert [chunk.section for chunk in chunks] == [
        "Experience · Figma",
        "Project · Wearly",
        "Education",
        "Skills",
    ]


def test_resume_job_chunk_has_title_dates_and_bullets() -> None:
    job = chunk_resume(make_profile(), extracted_text=None)[0]

    assert job.content == (
        "Software Engineering Intern, Figma\n"
        "San Francisco, CA · Jun 2025 to Aug 2025\n"
        "- Built a canvas export feature\n"
        "- Cut export time by 40%"
    )


def test_resume_current_project_says_present() -> None:
    project = chunk_resume(make_profile(), extracted_text=None)[1]

    assert project.content == "Wearly\n2025 to Present\n- Next.js"


def test_resume_skills_chunk_lists_skills_and_certifications() -> None:
    skills = chunk_resume(make_profile(), extracted_text=None)[-1]

    assert skills.content == "Skills: Python, Docker\nCertifications: AWS Cloud Practitioner"


def test_resume_without_profile_uses_extracted_text() -> None:
    chunks = chunk_resume(None, extracted_text="Jane Doe\nPython, SQL\n\nFigma intern, 2025")

    assert chunks == [
        TextChunk(content="Jane Doe\nPython, SQL\n\nFigma intern, 2025", section="Resume")
    ]


def test_resume_with_nothing_has_no_chunks() -> None:
    assert chunk_resume(None, extracted_text=None) == []
