"""Tests for the endpoints that change data.

Every test here starts from the same seeded database, because conftest.py
truncates and reloads the seed before each one.
"""


def test_posting_a_valid_ticket_returns_201_and_defaults_status_to_open(client):
    r = client.post("/tickets", json={
        "title": "Monitor flickering",
        "category": "hardware",
        "priority": "urgent",
        "requester_id": 1,
    })
    assert r.status_code == 201
    assert r.json()["status"] == "open"


def test_posting_a_ticket_with_an_unknown_requester_returns_404(client):
    r = client.post("/tickets", json={
        "title": "Nobody's ticket",
        "category": "software",
        "priority": "low",
        "requester_id": 9999,
    })
    assert r.status_code == 404


def test_registering_the_same_email_twice_returns_409(client):
    body = {
        "full_name": "Jane Doe",
        "email": "jane.doe@example.com",
        "role": "requester",
        "building": "Central Office",
    }

    first = client.post("/people", json=body)
    assert first.status_code == 201

    second = client.post("/people", json=body)
    assert second.status_code == 409


def test_an_open_ticket_cannot_jump_straight_to_resolved(client):
    # Ticket 3 is open in the seed, and the transition table only allows
    # open -> in_progress or open -> closed.
    r = client.patch("/tickets/3/status", json={"status": "resolved"})
    assert r.status_code == 409


def test_resolving_without_a_resolution_note_is_rejected(client):
    # Ticket 1 is in_progress, so in_progress -> resolved is a legal move.
    # It fails on the next rule instead: a resolved ticket needs a note.
    r = client.patch("/tickets/1/status", json={"status": "resolved"})
    assert r.status_code == 422

