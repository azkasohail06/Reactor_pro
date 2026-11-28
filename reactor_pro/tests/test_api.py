"""API tests. The database is replaced by a dictionary."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from backend import db, main


@pytest.fixture
def client(monkeypatch):
    runs = {}

    def save(run):
        runs[len(runs) + 1] = run
        return len(runs)

    monkeypatch.setattr(db, "save", save)
    monkeypatch.setattr(db, "get", lambda i: {"id": i, **runs[i]} if i in runs else None)
    monkeypatch.setattr(db, "recent", lambda: [{"id": i, **r} for i, r in runs.items()])
    return TestClient(main.app, base_url="http://localhost")


def test_create_list_and_predict(client):
    made = client.post("/api/runs", json={"strategy": "ei", "iterations": 2})
    assert made.status_code == 201
    run = made.json()
    assert client.get("/api/runs").json()[0]["id"] == run["id"]
    res = client.post(f"/api/runs/{run['id']}/predict", json={"x": run["X"][0]})
    assert res.status_code == 200


def test_bad_input(client):
    assert client.post("/api/runs", json={"strategy": "nope"}).status_code == 422
    assert client.post("/api/runs", content="x").status_code == 415
    assert client.get("/api/runs/99").status_code == 404
