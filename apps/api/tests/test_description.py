URL = "https://jobs.example.com/figma/42"


def create(client, headers, **fields):
    payload = {"company_name": "Figma", "title": "SWE Intern", "url": URL, **fields}
    return client.post("/applications", json=payload, headers=headers)


def test_description_is_saved_and_returned(client, headers_for):
    created = create(client, headers_for(), description="Build the canvas.").json()

    detail = client.get(f"/applications/{created['id']}", headers=headers_for()).json()

    assert created["description"] == "Build the canvas."
    assert detail["description"] == "Build the canvas."


def test_description_is_optional(client, headers_for):
    response = create(client, headers_for())

    assert response.status_code == 201
    assert response.json()["description"] is None


def test_list_leaves_out_the_description(client, headers_for):
    create(client, headers_for(), description="Build the canvas.")

    item = client.get("/applications", headers=headers_for()).json()["items"][0]

    assert "description" not in item


def test_reused_posting_gets_a_missing_description(client, headers_for):
    create(client, headers_for("sub-a"))
    second = create(client, headers_for("sub-b"), description="Build the canvas.").json()

    assert second["description"] == "Build the canvas."


def test_reused_posting_keeps_an_existing_description(client, headers_for):
    create(client, headers_for("sub-a"), description="Original text.")
    second = create(client, headers_for("sub-b"), description="Different text.").json()

    assert second["description"] == "Original text."


def test_description_too_long_is_422(client, headers_for):
    response = create(client, headers_for(), description="x" * 50_001)

    assert response.status_code == 422
