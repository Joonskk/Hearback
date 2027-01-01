import pytest
from sqlalchemy import func, select

from app.models import VISA_STATUSES, User, UserProfile

EMPTY = {
    "work_authorized": None,
    "needs_sponsorship": None,
    "citizenship": None,
    "visa_status": None,
}
ANSWERS = {
    "work_authorized": True,
    "needs_sponsorship": True,
    "citizenship": "neither",
    "visa_status": "f1_cpt",
}


def test_a_new_user_has_no_answers(client, db, headers_for):
    response = client.get("/profile", headers=headers_for())

    assert response.status_code == 200
    assert response.json() == EMPTY
    assert db.scalar(select(func.count()).select_from(UserProfile)) == 0


def test_answers_are_saved(client, headers_for):
    response = client.put("/profile", headers=headers_for(), json=ANSWERS)

    assert response.status_code == 200
    assert response.json() == ANSWERS
    assert client.get("/profile", headers=headers_for()).json() == ANSWERS


def test_every_visa_status_can_be_saved(client, headers_for):
    for visa_status in VISA_STATUSES:
        answers = ANSWERS | {"visa_status": visa_status}
        assert client.put("/profile", headers=headers_for(), json=answers).status_code == 200


def test_saving_again_replaces_the_answers(client, db, headers_for):
    client.put("/profile", headers=headers_for(), json=ANSWERS)
    changed = {
        "work_authorized": True,
        "needs_sponsorship": False,
        "citizenship": "permanent_resident",
        "visa_status": None,
    }
    client.put("/profile", headers=headers_for(), json=changed)

    assert client.get("/profile", headers=headers_for()).json() == changed
    assert db.scalar(select(func.count()).select_from(UserProfile)) == 1


def test_an_answer_can_be_cleared(client, headers_for):
    client.put("/profile", headers=headers_for(), json=ANSWERS)
    client.put("/profile", headers=headers_for(), json=EMPTY)

    assert client.get("/profile", headers=headers_for()).json() == EMPTY


def test_each_user_has_their_own_answers(client, headers_for):
    client.put("/profile", headers=headers_for("sub-a"), json=ANSWERS)
    assert client.get("/profile", headers=headers_for("sub-b")).json() == EMPTY

    client.put("/profile", headers=headers_for("sub-b"), json=EMPTY)
    assert client.get("/profile", headers=headers_for("sub-a")).json() == ANSWERS


@pytest.mark.parametrize(
    "body",
    [
        ANSWERS | {"citizenship": "martian"},
        ANSWERS | {"visa_status": "z9"},
        ANSWERS | {"needs_sponsorship": "maybe"},
        {"needs_sponsorship": True},
    ],
    ids=["unknown citizenship", "unknown visa", "not yes or no", "missing answer"],
)
def test_invalid_answers_are_rejected(client, headers_for, body):
    response = client.put("/profile", headers=headers_for(), json=body)

    assert response.status_code == 422
    assert client.get("/profile", headers=headers_for()).json() == EMPTY


def test_profile_needs_sign_in(client):
    assert client.get("/profile").status_code == 401
    assert client.put("/profile", json=ANSWERS).status_code == 401


def test_deleting_a_user_deletes_their_answers(client, db, headers_for):
    client.put("/profile", headers=headers_for(), json=ANSWERS)

    db.delete(db.scalar(select(User)))
    db.flush()

    assert db.scalar(select(func.count()).select_from(UserProfile)) == 0
