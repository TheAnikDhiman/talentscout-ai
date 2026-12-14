import json

import pytest
from starlette.testclient import TestClient

from web import app


@pytest.fixture()
def client():
    with TestClient(app, base_url="http://localhost") as browser:
        yield browser


def call(client, url, **data):
    response = client.post("/api/" + url, json=data)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    return [json.loads(line) for line in response.text.splitlines()]


def test_dashboard(client):
    assert "/app.js" in client.get("/").text
    assert client.get("/app.js").status_code == client.get("/app.css").status_code == 200
    assert client.get("/.env").status_code == 404
    packets = call(client, "start", query="Software Engineer in Austin", mode="demo")
    assert packets[0]["event"]["node"] == "interpret"
    result = packets[-1]["result"]
    assert "SYNTHETIC" in result["markdown"]
    assert len(result["brief"]["evidence"]) == 31 and result["counts"]["api"] == 0
    assert "token" not in result


def test_pause_resume_approval(client):
    a = call(client, "start", query="Engineer in Texas", mode="demo", approve=True)[-1][
        "result"
    ]
    assert a["pause"]["kind"] == "clarify"
    b = call(client, "resume", token=a["token"], answer="Software Engineer in Austin")[-1][
        "result"
    ]
    assert b["pause"]["kind"] == "approve" and not b["searches"]
    assert b["token"] != a["token"]
    assert "error" in call(client, "resume", token=a["token"], answer="invalid")[-1]
    c = call(client, "resume", token=b["token"], answer=True)[-1]["result"]
    assert c["brief"]["notes"]["history"] == b["history"]
    assert c["status"] == "complete"


def test_cancel(client):
    r = call(client, "start", query="Data Analyst in Bengaluru", mode="demo", approve=True)[
        -1
    ]["result"]
    final = call(client, "resume", token=r["token"], answer=False)[-1]["result"]
    assert final["status"] == "cancelled" and final["counts"]["api"] == 0


def test_validate(client):
    for request in [
        {"query": " ", "mode": "demo"},
        {"mode": "demo", "query": "test", "target": 1000},
        {"query": "test", "mode": "fake"},
    ]:
        assert client.post("/api/start", json=request).status_code == 422
    assert (
        client.post(
            "/api/start", headers={"origin": "https://example.org"}, json={}
        ).status_code
        == 403
    )
    assert client.post("/api/start", content="x").status_code == 415
    assert client.post("/api/start", json={"query": "a" * 9000}).status_code == 413
