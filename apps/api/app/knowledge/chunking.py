"""Splitting source text into search-sized chunks.

Plain functions: text in, chunks out. No database and no API calls, so they are
easy to test. Each source is split along its own structure (posting paragraphs,
one resume entry per chunk) instead of every N characters, so a requirement or
a bullet is never cut in half.
"""

import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.schemas import ActivityItem, ExperienceItem, ProjectItem, ResumeProfile

# Sizes are in tokens, the unit embedding models count. About 4 characters of
# English make one token, which is close enough for choosing chunk sizes.
TARGET_TOKENS = 300
MAX_TOKENS = 500
OVERLAP_TOKENS = 50

# A short line on its own, like "Requirements" or "What you'll do:", is a heading.
MAX_HEADING_CHARS = 60

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class TextChunk:
    content: str
    # Where the chunk came from, e.g. "Requirements" or "Experience · Figma".
    section: str | None = None


def estimate_tokens(text: str) -> int:
    return len(text) // 4 + 1


# For a paragraph too long to be one chunk. It tries each separator in order:
# line breaks first, then sentence ends, then spaces, so it cuts at the most
# natural place that makes the pieces fit. Neighbouring pieces share about
# OVERLAP_TOKENS of text, so an idea that spans a cut appears whole in one of them.
_long_paragraph_splitter = RecursiveCharacterTextSplitter(
    chunk_size=TARGET_TOKENS,
    chunk_overlap=OVERLAP_TOKENS,
    length_function=estimate_tokens,
    separators=["\n", r"(?<=[.!?])\s+", " ", ""],
    is_separator_regex=True,
)


def chunk_posting(description: str) -> list[TextChunk]:
    """A job description, split by its headings and paragraphs."""
    chunks: list[TextChunk] = []
    for section, paragraphs in _sections(description):
        for content in _pack(paragraphs):
            chunks.append(TextChunk(content=content, section=section))
    return chunks


def chunk_note(note: str) -> list[TextChunk]:
    """An application's notes: usually one chunk, split like a posting if long."""
    paragraphs = _paragraphs(note)
    return [TextChunk(content=content, section="Notes") for content in _pack(paragraphs)]


def chunk_resume(profile: ResumeProfile | None, extracted_text: str | None) -> list[TextChunk]:
    """A resume: one chunk per job, project and activity, plus education and skills.

    If parsing failed there is no profile, so fall back to the raw PDF text.
    """
    if profile is None:
        if extracted_text is None:
            return []
        return [TextChunk(content=c, section="Resume") for c in _pack(_paragraphs(extracted_text))]

    entries: list[TextChunk] = []
    for job in profile.experience:
        lines = [
            f"{job.title}, {job.company}",
            _when_and_where(job.location, _dates(job)),
            *_bullets(job.bullets),
        ]
        entries.append(_entry(f"Experience · {job.company}", lines))
    for project in profile.projects:
        lines = [
            project.name,
            _when_and_where(project.link, _dates(project)),
            *_bullets(project.bullets),
        ]
        entries.append(_entry(f"Project · {project.name}", lines))
    for activity in profile.activities:
        lines = [
            f"{activity.role}, {activity.organization}",
            _when_and_where(activity.location, _dates(activity)),
            *_bullets(activity.bullets),
        ]
        entries.append(_entry(f"Activity · {activity.organization}", lines))

    education_lines: list[str] = []
    for school in profile.education:
        degree = _join(", ", [school.degree, school.major])
        education_lines.append(f"{school.school}: {degree}" if degree != "" else school.school)
        if school.gpa is not None:
            education_lines.append(f"GPA {school.gpa}")
        if len(school.coursework) > 0:
            education_lines.append("Coursework: " + ", ".join(school.coursework))
    if len(education_lines) > 0:
        entries.append(_entry("Education", education_lines))

    if len(profile.awards) > 0:
        entries.append(_entry("Awards", _bullets([award.title for award in profile.awards])))

    skill_lines: list[str] = []
    if len(profile.skills) > 0:
        skill_lines.append("Skills: " + ", ".join(profile.skills))
    if len(profile.certifications) > 0:
        skill_lines.append("Certifications: " + ", ".join(profile.certifications))
    if len(skill_lines) > 0:
        entries.append(_entry("Skills", skill_lines))

    # An entry is almost always one chunk, but a very long one is split like a posting.
    chunks: list[TextChunk] = []
    for entry in entries:
        for content in _pack([entry.content]):
            chunks.append(TextChunk(content=content, section=entry.section))
    return chunks


def _paragraphs(text: str) -> list[str]:
    """Blocks of text separated by blank lines, with spaces tidied up."""
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n"))
    paragraphs = []
    for block in blocks:
        lines = [line.strip() for line in block.split("\n") if line.strip() != ""]
        if len(lines) > 0:
            paragraphs.append("\n".join(lines))
    return paragraphs


def _is_heading(line: str) -> bool:
    line = line.strip()
    if len(line) > MAX_HEADING_CHARS:
        return False
    if line.endswith((".", ",", ";")):
        return False
    # Bullets are content, not headings.
    return not line.startswith(("-", "*", "•"))


def _clean_heading(line: str) -> str:
    return line.strip().lstrip("#").strip().rstrip(":").strip()


def _sections(text: str) -> list[tuple[str | None, list[str]]]:
    """Paragraphs grouped under the heading above them.

    A heading is a short line that is either a paragraph by itself or the first
    line of a paragraph with more lines under it (e.g. "Requirements" followed
    by bullets).
    """
    sections: list[tuple[str | None, list[str]]] = []
    heading: str | None = None
    paragraphs: list[str] = []

    for paragraph in _paragraphs(text):
        lines = paragraph.split("\n")
        if not _is_heading(lines[0]):
            paragraphs.append(paragraph)
            continue
        # A new heading closes the section before it.
        if len(paragraphs) > 0:
            sections.append((heading, paragraphs))
        heading = _clean_heading(lines[0])
        paragraphs = []
        if len(lines) > 1:
            paragraphs.append("\n".join(lines[1:]))

    if len(paragraphs) > 0:
        sections.append((heading, paragraphs))
    return sections


def _pack(paragraphs: list[str]) -> list[str]:
    """Join paragraphs into chunks of about TARGET_TOKENS, never over MAX_TOKENS."""
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for paragraph in paragraphs:
        tokens = estimate_tokens(paragraph)
        if tokens > MAX_TOKENS:
            # Too big for any chunk: close the current one, then split this one alone.
            if len(current) > 0:
                chunks.append("\n\n".join(current))
                current, current_tokens = [], 0
            chunks.extend(_split_long(paragraph))
            continue
        if len(current) > 0 and current_tokens + tokens > TARGET_TOKENS:
            chunks.append("\n\n".join(current))
            current, current_tokens = [], 0
        current.append(paragraph)
        current_tokens += tokens

    if len(current) > 0:
        chunks.append("\n\n".join(current))
    return chunks


def _split_long(paragraph: str) -> list[str]:
    """Split one paragraph that is too big for a single chunk."""
    return _long_paragraph_splitter.split_text(paragraph)


def _entry(section: str, lines: list[str]) -> TextChunk:
    content = "\n".join(line for line in lines if line != "")
    return TextChunk(content=content, section=section)


def _bullets(bullets: list[str]) -> list[str]:
    return [f"- {bullet}" for bullet in bullets]


def _month_year(month: int | None, year: int | None) -> str:
    if year is None:
        return ""
    if month is None:
        return str(year)
    return f"{MONTHS[month - 1]} {year}"


def _dates(item: ExperienceItem | ProjectItem | ActivityItem) -> str:
    """'Jun 2025 to Aug 2025', 'Jan 2026 to Present' or '' when no dates are known."""
    start = _month_year(item.start_month, item.start_year)
    end = "Present" if item.is_current else _month_year(item.end_month, item.end_year)
    if start != "" and end != "":
        return f"{start} to {end}"
    if start != "":
        return start
    return end


def _when_and_where(place: str | None, dates: str) -> str:
    return _join(" · ", [place, dates])


def _join(separator: str, parts: list[str | None]) -> str:
    """Join the parts that are filled in, skipping None and empty strings."""
    return separator.join(part for part in parts if part is not None and part != "")
