"""The Claude parser's own error handling, with a fake HTTP server instead of the real API."""

import json

import anthropic
import httpx2
import pytest

from app.llm import ClaudeResumeParser, ProfileExtractionError

PROFILE_JSON = json.dumps(
    {
        "is_resume": True,
        "header": {"name": "Jane Doe", "name_suffix": "Jr.", "other_urls": []},
        "education": [
            {
                "school": "UC Berkeley",
                "end_month": 5,
                "end_year": 2028,
                "coursework": ["Data Structures", "Probability"],
            }
        ],
        "experience": [
            {
                "title": "Software Engineering Intern",
                "company": "Figma",
                "start_month": 6,
                "start_year": 2026,
                "is_current": True,
                "bullets": ["Built canvas export"],
            }
        ],
        "projects": [],
        "activities": [{"role": "President", "organization": "Data Science Club", "bullets": []}],
        "awards": [{"title": "Dean's List", "issuer": "UC Berkeley", "year": 2025}],
        "skills": ["Python"],
        "certifications": [],
    }
)


def parser_answering(status: int = 200, text: str = PROFILE_JSON, stop: str = "end_turn"):
    """A ClaudeResumeParser whose HTTP requests get this canned answer."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        if status != 200:
            return httpx2.Response(
                status, json={"type": "error", "error": {"type": "api_error", "message": "down"}}
            )
        return httpx2.Response(
            200,
            json={
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-5",
                "content": [{"type": "text", "text": text}],
                "stop_reason": stop,
                "stop_sequence": None,
                "usage": {"input_tokens": 1000, "output_tokens": 200},
            },
        )

    parser = ClaudeResumeParser()
    parser.client = anthropic.Anthropic(
        api_key="test",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    return parser


def test_valid_answer_becomes_a_profile() -> None:
    profile = parser_answering().extract_profile("resume text")

    assert profile.header.name == "Jane Doe"
    assert profile.header.name_suffix == "Jr."
    assert profile.education[0].coursework == ["Data Structures", "Probability"]
    assert profile.experience[0].start_month == 6
    assert profile.activities[0].role == "President"
    assert profile.awards[0].year == 2025
    assert profile.skills == ["Python"]


def test_answer_in_code_fences_still_works() -> None:
    fenced = f"```json\n{PROFILE_JSON}\n```"

    profile = parser_answering(text=fenced).extract_profile("resume text")

    assert profile.header.name == "Jane Doe"


def test_api_error_becomes_a_friendly_error() -> None:
    with pytest.raises(ProfileExtractionError, match="Try again later"):
        parser_answering(status=500).extract_profile("resume text")


@pytest.mark.parametrize(
    "text, stop",
    [
        ('{"name": "Jane', "max_tokens"),  # cut off mid-answer
        ("", "refusal"),  # declined
        ('{"is_resume": true, "skills": "not a list"}', "end_turn"),  # wrong shape
        (  # month 13 doesn't exist
            '{"is_resume": true, "education": [{"school": "UC Berkeley", "end_month": 13}]}',
            "end_turn",
        ),
    ],
)
def test_unusable_answer_is_never_trusted(text: str, stop: str) -> None:
    with pytest.raises(ProfileExtractionError):
        parser_answering(text=text, stop=stop).extract_profile("resume text")


def test_document_that_is_not_a_resume_is_rejected() -> None:
    not_a_resume = json.dumps(
        {
            "is_resume": False,
            "header": {},
            "education": [],
            "experience": [],
            "projects": [],
            "activities": [],
            "awards": [],
            "skills": [],
            "certifications": [],
        }
    )

    with pytest.raises(ProfileExtractionError, match="doesn't look like a resume"):
        parser_answering(text=not_a_resume).extract_profile("Lecture 3: linear regression")
