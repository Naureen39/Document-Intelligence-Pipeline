import pytest
from fastapi.testclient import TestClient

from api.app import main


@pytest.fixture()
def client(monkeypatch):
    calls = {"created": [], "queued": []}
    monkeypatch.setattr(main, "init_db", lambda: None)
    monkeypatch.setattr(main, "create_job", lambda job_id, text: calls["created"].append((job_id, text)))
    monkeypatch.setattr(main, "enqueue", lambda payload: calls["queued"].append(payload))
    with TestClient(main.app) as c:
        c.calls = calls
        yield c


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ingest_text_queues_job(client):
    response = client.post("/ingest", data={"raw_text": "Invoice #X1 Total 5"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "QUEUED"
    assert client.calls["created"][0][0] == body["job_id"]
    assert client.calls["queued"][0]["input_text"] == "Invoice #X1 Total 5"


def test_ingest_file_is_read_as_text(client):
    response = client.post("/ingest", files={"file": ("inv.txt", b"Invoice #F2 Total 9", "text/plain")})
    assert response.status_code == 200
    assert client.calls["queued"][0]["input_text"] == "Invoice #F2 Total 9"


def test_ingest_without_input_is_rejected(client):
    response = client.post("/ingest")
    assert response.status_code == 400


def test_result_not_found(client, monkeypatch):
    monkeypatch.setattr(main, "get_job", lambda job_id: None)
    assert client.get("/result/missing").status_code == 404


def test_result_completed(client, monkeypatch):
    row = {
        "id": "j1",
        "status": "COMPLETED",
        "summary": "done",
        "error": None,
        "result_json": {
            "document_type": "invoice", "invoice_number": "INV-1", "invoice_date": "2026-01-01",
            "vendor_name": "Acme", "currency": "USD", "total_amount": 10.0,
        },
    }
    monkeypatch.setattr(main, "get_job", lambda job_id: row)
    body = client.get("/result/j1").json()
    assert body["status"] == "COMPLETED"
    assert body["extraction"]["invoice_number"] == "INV-1"
