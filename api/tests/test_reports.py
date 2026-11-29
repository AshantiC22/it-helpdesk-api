from datetime import datetime, timezone


def test_overdue_returns_only_unresolved_tickets_past_due(client):
    r = client.get("/tickets?overdue=true")
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) > 0

    now = datetime.now(timezone.utc)
    for t in items:
        assert t["status"] not in ("resolved", "closed")
        assert datetime.fromisoformat(t["due_at"]) < now


def test_overdue_leaves_out_nothing_that_is_overdue(client):
    everything = client.get("/tickets?limit=200").json()["items"]
    overdue = client.get("/tickets?overdue=true").json()["items"]

    now = datetime.now(timezone.utc)
    should_be_overdue = {
        t["id"] for t in everything
        if t["status"] not in ("resolved", "closed")
        and datetime.fromisoformat(t["due_at"]) < now
    }
    assert {t["id"] for t in overdue} == should_be_overdue