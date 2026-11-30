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

def test_workload_includes_a_technician_with_zero_tickets(client):
    r = client.get("/reports/workload")
    assert r.status_code == 200

    counts = {row["full_name"]: row["tickets"] for row in r.json()}
    assert counts == {"Tasha Wells": 4, "Marcus Bell": 3, "Derek Young": 0}


def test_an_invalid_status_on_the_workload_report_is_rejected(client):
    r = client.get("/reports/workload?status=almost_done")
    assert r.status_code == 422

def test_report_resolution_time(client):
    r = client.get("/reports/resolution-time")
    assert r.status_code == 200
    assert len(r.json()) == 13

def test_repeat_devices_gives_tied_devices_the_same_rank(client):
    r = client.get("/reports/repeat-devices")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 9
    assert [row["rnk"] for row in rows] == [1, 2, 2, 2, 5, 5, 5, 5, 5]


def test_overdue_report_lists_unresolved_tickets_worst_first(client):
    r = client.get("/reports/overdue")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 6
    hours = [row["hours_overdue"] for row in rows]
    assert hours == sorted(hours, reverse=True)
    assert rows[0]["id"] == 2