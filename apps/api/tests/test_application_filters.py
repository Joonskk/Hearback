"""Filters on GET /applications. Every match must come back, and nothing else."""

import pytest


@pytest.fixture
def add(client, headers_for):
    def _add(company: str, *, sub: str = "sub-a", **fields) -> str:
        body = {"company_name": company, "title": "SWE Intern", **fields}
        response = client.post("/applications", json=body, headers=headers_for(sub))
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return _add


@pytest.fixture
def companies(client, headers_for):
    """The companies on every page together, for one set of filters."""

    def _companies(sub: str = "sub-a", **filters) -> list[str]:
        found: list[str] = []
        cursor = None
        while True:
            params = dict(filters)
            if cursor is not None:
                params["cursor"] = cursor
            response = client.get("/applications", params=params, headers=headers_for(sub))
            assert response.status_code == 200, response.text
            body = response.json()
            found += [item["company_name"] for item in body["items"]]
            cursor = body["next_cursor"]
            if cursor is None:
                return found

    return _companies


def test_a_word_is_found_in_the_title_the_description_and_the_notes(add, companies) -> None:
    add("Title", title="Python Developer")
    add("Description", description="You know python, or want to learn it.")
    add("Notes", notes="They asked about Python")
    add("None", description="We use Go.")

    assert set(companies(mentions="Python")) == {"Title", "Description", "Notes"}


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("Java", {"Java"}),
        ("JavaScript", {"JavaScript"}),
        ("C", {"C"}),
        ("C++", {"C++"}),
        ("node", {"Node"}),
        ("machine learning", {"ML"}),
        (".*", set()),
        ("%", set()),
    ],
)
def test_only_the_exact_word_counts(add, companies, word: str, expected: set[str]) -> None:
    add("Java", description="Java, SQL")
    add("JavaScript", description="JavaScript/TypeScript")
    add("C", description="Go or C.")
    add("C++", description="Experience with C++")
    add("Node", description="Node.js services")
    add("ML", description="A Machine Learning team")

    assert set(companies(mentions=word)) == expected


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("san jose", {"Adobe"}),
        ("CA", {"Adobe", "Figma"}),  # not Chicago
        ("Chicago", {"Citadel"}),
    ],
)
def test_location(add, companies, location: str, expected: set[str]) -> None:
    add("Adobe", location="San Jose, CA")
    add("Figma", location="San Francisco, CA")
    add("Citadel", location="Chicago, IL")
    add("Unknown")

    assert set(companies(location=location)) == expected


def test_dates_include_both_days(add, companies) -> None:
    add("Before", applied_at="2026-10-23T23:59:59Z")
    add("First", applied_at="2026-10-24T00:00:00Z")
    add("Last", applied_at="2026-10-31T23:59:59Z")
    add("After", applied_at="2026-11-01T00:00:00Z")

    assert companies(applied_from="2026-10-24") == ["After", "Last", "First"]
    assert companies(applied_from="2026-10-24", applied_to="2026-10-31") == ["Last", "First"]


def test_filters_combine(add, companies) -> None:
    add("Match", location="San Jose, CA", description="Python")
    add("Wrong city", location="Austin, TX", description="Python")
    add("Wrong skill", location="San Jose, CA", description="Go")

    assert companies(location="San Jose", mentions="Python", status="applied") == ["Match"]
    assert companies(location="San Jose", mentions="Python", status="offer") == []


def test_a_filtered_list_can_be_read_to_the_end(add, companies) -> None:
    for n in range(7):
        add(f"Python {n}", description="Python")
        add(f"Go {n}", description="Go")

    found = companies(mentions="Python", limit=3)

    assert len(found) == 7
    assert set(found) == {f"Python {n}" for n in range(7)}


def test_filters_never_show_another_users_applications(add, companies) -> None:
    add("Theirs", sub="sub-b", location="San Jose, CA", description="Python")

    assert companies(mentions="Python") == []
    assert companies(location="San Jose") == []


@pytest.mark.parametrize(
    "params", [{"applied_from": "yesterday"}, {"mentions": " "}, {"limit": 101}, {"status": "x"}]
)
def test_bad_filters_are_422(client, headers_for, params: dict) -> None:
    assert client.get("/applications", params=params, headers=headers_for()).status_code == 422


def test_location_can_be_added_and_cleared(client, headers_for, add) -> None:
    path = f"/applications/{add('Adobe')}"

    added = client.patch(path, json={"location": " San Jose, CA "}, headers=headers_for()).json()
    cleared = client.patch(path, json={"location": None}, headers=headers_for()).json()

    assert added["location"] == "San Jose, CA"
    assert cleared["location"] is None


def test_a_location_belongs_to_one_user(client, headers_for, add) -> None:
    url = "https://jobs.example.com/adobe/1"
    mine = add("Adobe", url=url, location="San Jose, CA")
    add("Adobe", sub="sub-b", url=url, location="New York, NY")

    application = client.get(f"/applications/{mine}", headers=headers_for()).json()

    assert application["location"] == "San Jose, CA"
