"""Getting plain text out of a PDF."""

import io

from pypdf import PdfReader


class PdfTextError(Exception):
    """The PDF couldn't be read, or it has no text we can use."""


# Fewer characters than this means there's no real text layer (e.g. a scanned image).
MIN_TEXT_CHARS = 200
# Real resumes are far below this; anything bigger is not a resume.
MAX_TEXT_CHARS = 50_000


def extract_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        # Broken files make pypdf raise many different error types, not just
        # PdfReadError. Whatever it is, the answer for the user is the same.
        raise PdfTextError("This file isn't a readable PDF.") from exc

    text = "\n".join(pages).strip()
    if len(text) < MIN_TEXT_CHARS:
        raise PdfTextError(
            "We couldn't find text in this PDF. If it's a scanned image, "
            "export your resume from Word or Google Docs as a PDF and upload that."
        )
    if len(text) > MAX_TEXT_CHARS:
        raise PdfTextError("This PDF has too much text to be a resume.")
    return text
