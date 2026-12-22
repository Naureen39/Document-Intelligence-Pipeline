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


SAMPLE_ROWS = [
    {"id": "j2", "status": "COMPLETED", "summary": "second", "created_at": None},
    {"id": "j1", "status": "FAILED", "summary": None, "created_at": None},
]


def test_jobs_lists_rows(client, monkeypatch):
    seen = {}

    def fake_list(limit, offset, status):
        seen.update(limit=limit, offset=offset, status=status)
        return SAMPLE_ROWS

    monkeypatch.setattr(main, "list_jobs", fake_list)
    body = client.get("/jobs").json()
    assert body["count"] == 2
    assert [j["job_id"] for j in body["jobs"]] == ["j2", "j1"]
    assert seen == {"limit": 20, "offset": 0, "status": None}


def test_jobs_status_filter_is_upper_cased(client, monkeypatch):
    seen = {}

    def fake_list(limit, offset, status):
        seen["status"] = status
        return []

    monkeypatch.setattr(main, "list_jobs", fake_list)
    assert client.get("/jobs", params={"status": "failed"}).status_code == 200
    assert seen["status"] == "FAILED"


def test_jobs_rejects_unknown_status(client):
    assert client.get("/jobs", params={"status": "DONE"}).status_code == 400


def test_jobs_rejects_bad_paging(client):
    assert client.get("/jobs", params={"limit": 0}).status_code == 422
    assert client.get("/jobs", params={"limit": 101}).status_code == 422
    assert client.get("/jobs", params={"offset": -1}).status_code == 422


def test_oversized_file_is_rejected(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/ingest", files={"file": ("big.txt", b"x" * 50, "text/plain")})
    assert response.status_code == 413
    assert client.calls["queued"] == []


def test_oversized_text_is_rejected(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/ingest", data={"raw_text": "y" * 50})
    assert response.status_code == 413


def test_file_at_the_limit_is_accepted(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/ingest", files={"file": ("ok.txt", b"x" * 10, "text/plain")})
    assert response.status_code == 200
