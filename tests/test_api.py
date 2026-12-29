import json
from fastapi.testclient import TestClient

import api


def test_health_and_index(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "HISTORY_FILE", tmp_path / "history.json")
    client = TestClient(api.app)

    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.json() == {"status": "ok"}

    res_index = client.get("/")
    assert res_index.status_code == 200
    assert "SubnetCalc CI" in res_index.text


def test_subnet_post_and_history_deduplicated(monkeypatch, tmp_path):
    history_path = tmp_path / "history.json"
    monkeypatch.setattr(api, "HISTORY_FILE", history_path)
    client = TestClient(api.app)

    res = client.post("/subnet", json={"ip": "192.168.1.10", "prefix": 24})
    assert res.status_code == 200
    payload = res.json()
    assert payload["network"] == "192.168.1.0"
    assert payload["broadcast"] == "192.168.1.255"
    assert isinstance(payload["rows"], list)

    hist = client.get("/history")
    assert hist.status_code == 200
    items = hist.json()["items"]
    assert len(items) == 1

    params = [row["Parameter"] for row in items[0]["results"]]
    assert len(params) == len(set(params))
    assert items[0]["ip"] == "192.168.1.10"
    assert str(items[0]["prefix"]) == "24"

    raw = json.loads(history_path.read_text(encoding="utf-8"))
    assert len(raw) == 1


def test_subnet_invalid_prefix_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "HISTORY_FILE", tmp_path / "history.json")
    client = TestClient(api.app)

    res = client.post("/subnet", json={"ip": "192.168.1.10", "prefix": 99})
    assert res.status_code == 422