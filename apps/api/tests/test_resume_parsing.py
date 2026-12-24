"""Resume parsing after upload. The LLM is always the fake from conftest.py."""

import uuid

from fpdf import FPDF
from sqlalchemy import select

from app.config import settings
from app.llm import ProfileExtractionError
from app.models import Document

RESUME_TEXT = (
    "Jane Doe\n"
    "Skills: Python, FastAPI, PostgreSQL, AWS\n"
    "Software Engineering Intern, Figma, Jun 2025 - Aug 2025\n"
    "- Built a canvas export feature used by 10,000 designers\n"
    "B.A. Statistics, UC Berkeley, May 2028\n"
)


def make_pdf(text: str) -> bytes:
    """A real PDF with selectable text, like one exported from Google Docs."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    if text != "":
        pdf.multi_cell(0, 6, text)
    return bytes(pdf.output())


def upload(client, headers, s3_client, data: bytes) -> dict:
    """Run the whole upload flow and return the /complete response."""
    body = {
        "name": "SWE resume",
        "filename": "resume.pdf",
        "content_type": "application/pdf",
        "size_bytes": len(data),
    }
    started = client.post("/resumes/upload-url", json=body, headers=headers).json()
    me = client.get("/me", headers=headers).json()
    key = f"resumes/{me['id']}/{started['resume_id']}.pdf"
    s3_client.put_object(Bucket=settings.s3_bucket, Key=key, Body=data)

    response = client.post(f"/resumes/{started['resume_id']}/complete", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_upload_is_parsed_into_a_profile(client, headers_for, s3_client, fake_parser) -> None:
    resume = upload(client, headers_for(), s3_client, make_pdf(RESUME_TEXT))

    assert resume["parse_status"] == "parsed"
    assert resume["parse_error"] is None
    assert resume["parsed_profile"]["skills"] == ["Python", "FastAPI"]
    # The parser got the text pulled out of the PDF.
    assert "Software Engineering Intern, Figma" in fake_parser.calls[0]


def test_profile_is_returned_by_get(client, headers_for, s3_client) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))

    detail = client.get(f"/resumes/{resume['id']}", headers=headers).json()

    assert detail["parsed_profile"]["header"]["name"] == "Jane Doe"


def test_list_leaves_out_the_profile(client, headers_for, s3_client) -> None:
    headers = headers_for()
    upload(client, headers, s3_client, make_pdf(RESUME_TEXT))

    item = client.get("/resumes", headers=headers).json()[0]

    assert "parsed_profile" not in item


def test_pdf_without_text_fails_without_calling_the_llm(
    client, headers_for, s3_client, fake_parser
) -> None:
    resume = upload(client, headers_for(), s3_client, make_pdf(""))

    assert resume["parse_status"] == "failed"
    assert "couldn't find text" in resume["parse_error"]
    assert fake_parser.calls == []


def test_file_that_is_not_a_pdf_fails(client, headers_for, s3_client) -> None:
    resume = upload(client, headers_for(), s3_client, b"this is not a pdf")

    assert resume["parse_status"] == "failed"
    assert resume["parse_error"] == "This file isn't a readable PDF."


def test_broken_pdf_fails(client, headers_for, s3_client) -> None:
    # A real PDF cut off after 300 bytes, like a corrupted download.
    resume = upload(client, headers_for(), s3_client, make_pdf(RESUME_TEXT)[:300])

    assert resume["parse_status"] == "failed"
    assert resume["parse_error"] == "This file isn't a readable PDF."


def test_llm_failure_marks_the_resume_failed(client, headers_for, s3_client, fake_parser) -> None:
    fake_parser.error = ProfileExtractionError("The AI service is down.")

    resume = upload(client, headers_for(), s3_client, make_pdf(RESUME_TEXT))

    assert resume["parse_status"] == "failed"
    assert resume["parse_error"] == "The AI service is down."
    assert resume["parsed_profile"] is None


def test_complete_twice_parses_once(client, headers_for, s3_client, fake_parser) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))

    client.post(f"/resumes/{resume['id']}/complete", headers=headers)

    assert len(fake_parser.calls) == 1


def resume_document(db, resume: dict) -> Document | None:
    return db.scalar(
        select(Document).where(
            Document.source_type == "resume", Document.source_id == uuid.UUID(resume["id"])
        )
    )


def test_parsed_resume_is_indexed(client, headers_for, s3_client, db) -> None:
    resume = upload(client, headers_for(), s3_client, make_pdf(RESUME_TEXT))

    document = resume_document(db, resume)
    assert document.title == "Resume · SWE resume"
    assert document.index_status == "indexed"
    # The fake parser's profile has only skills, so there's one chunk.
    assert [chunk.content for chunk in document.chunks] == ["Skills: Python, FastAPI"]


def test_failed_parse_is_indexed_from_the_text(
    client, headers_for, s3_client, db, fake_parser
) -> None:
    fake_parser.error = ProfileExtractionError("The AI service is down.")

    resume = upload(client, headers_for(), s3_client, make_pdf(RESUME_TEXT))

    document = resume_document(db, resume)
    assert "Software Engineering Intern, Figma" in document.chunks[0].content


def test_renaming_a_resume_reindexes_it(client, headers_for, s3_client, db, fake_embedder) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))

    client.patch(f"/resumes/{resume['id']}", json={"name": "Data resume"}, headers=headers)

    assert resume_document(db, resume).title == "Resume · Data resume"
    assert fake_embedder.calls[-1][0].startswith("Resume · Data resume")
