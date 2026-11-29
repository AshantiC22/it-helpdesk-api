def test_health_reports_the_database_is_up(client): #client is being referred to tests/conftest.py
    r = client.get("/health")#look in the main.py file to retrieve the decorator
    assert r.status_code == 200
    assert r.json()["database"] == "up"