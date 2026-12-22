# Document Intelligence Pipeline

![tests](https://github.com/Naureen39/Document-Intelligence-Pipeline/actions/workflows/tests.yml/badge.svg)

An asynchronous pipeline that turns raw invoice text into validated, structured JSON. The service is split into an API, a queue, a worker and a database, each in its own container, so ingestion and processing scale and fail independently. The current extractor is rule-based. The pipeline around it is built so a model-based extractor can replace it without touching the API.

## Architecture

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant P as Postgres
    participant Q as Redis
    participant W as Worker
    C->>A: POST /ingest (raw_text or file)
    A->>P: insert job, status QUEUED
    A->>Q: RPUSH job_id and input_text
    A-->>C: job_id, QUEUED
    W->>Q: BLPOP
    W->>P: status PROCESSING
    W->>W: extract fields and build summary
    W->>P: save result, status COMPLETED
    C->>A: GET /result/job_id
    A->>P: read job
    A-->>C: status, summary, extraction
```

Job lifecycle:

```mermaid
stateDiagram-v2
    [*] --> QUEUED: ingest
    QUEUED --> PROCESSING: worker picks up job
    PROCESSING --> COMPLETED: extraction saved
    PROCESSING --> FAILED: exception, error stored
    COMPLETED --> [*]
    FAILED --> [*]
```

| Component | Responsibility |
|---|---|
| `api` | Validates input, writes the job row, enqueues the payload, serves results |
| `worker` | Consumes the queue, runs extraction, validates against the shared schema, records the outcome |
| `shared` | Pydantic models used by both services, so the contract lives in one place |
| `redis` | FIFO job queue (`RPUSH` / `BLPOP`) |
| `postgres` | Durable job state, input text, result JSON, summary and error |

## Request flow

1. The client sends `raw_text` or a file to `POST /ingest`. Input that is empty returns HTTP 400.
2. The API creates a UUID job id, inserts the row with status `QUEUED` and pushes `{job_id, input_text}` onto Redis.
3. The worker pops the job and sets `PROCESSING`.
4. The extractor produces an `InvoiceExtraction`, and a summary is generated.
5. The worker stores the result with status `COMPLETED`. An exception sets `FAILED` and stores the error text.
6. The client polls `GET /result/{job_id}`. An unknown id returns HTTP 404.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |
| POST | `/ingest` | Form fields `raw_text` or `file`. Returns `{job_id, status}` |
| GET | `/result/{job_id}` | Returns status, summary, extraction and error |
| GET | `/jobs` | Recent jobs, optional `status`, `limit` (1 to 100), `offset` |

## Retries

The worker tries each job up to `MAX_ATTEMPTS` times (default 3), waiting `RETRY_DELAY_SECONDS` (default 1) between attempts, before marking it `FAILED`.

## Data contract

| Field | Type | Required |
|---|---|---|
| `document_type` | string, default `invoice` | yes |
| `invoice_number` | string | yes |
| `invoice_date` | string, `YYYY-MM-DD` | yes |
| `vendor_name` | string | yes |
| `currency` | string | yes |
| `total_amount` | float | yes |
| `due_date`, `tax_amount`, `po_number`, `payment_terms` | string, float, string, string | filled when found |
| `line_items`, `billing_address`, `shipping_address` | optional | in the schema, not yet extracted |
| `confidence_score` | float 0 to 1 | weighted share of fields found |

Fields that cannot be found fall back to `UNKNOWN`, `UNKNOWN_VENDOR`, `1970-01-01`, `USD` and `0.0`, so a downstream consumer should treat those values as "not found".

## Design decisions

- **Queue between API and worker.** The API returns as soon as the job is stored, and slow or failing extraction never blocks a request.
- **Postgres as the source of truth.** Job status survives a worker restart. Redis only carries work.
- **Shared schema package.** Both services import the same models, so a change to the contract is made once.
- **Rule-based extractor first.** Regular expressions keep the behaviour easy to test while the service boundaries are settled.

## Run it

```
cp .env.example .env
docker compose up --build
curl http://localhost:8000/health
```

Submit an invoice and read the result:

```
curl -X POST http://localhost:8000/ingest \
  -F $'raw_text=Invoice #INV-1001
From: Acme Corporation
Invoice Date: 2026-03-01
Currency: USD
Total Amount Due: 1200.50'

curl http://localhost:8000/result/<job_id>
```

You can also upload a text file with `-F "file=@sample_data/invoice_1.txt"`.

## Tests

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ruff check .
```

The tests use Python 3.10 or newer (the Docker images use 3.11). The API tests replace the database and the queue with stubs, so they need no running services. They cover the field extraction, the defaults when nothing matches, and the `/health`, `/ingest` and `/result` endpoints.

## Repository layout

```
api/            FastAPI app, database and queue clients
worker/         queue consumer, extraction rules, database updates
shared/         schemas shared by both services
docs/           architecture notes
infra/k8s/      placeholder for Kubernetes manifests
sample_data/    example invoice
tests/          pytest suite
docker-compose.yml
```

## Limitations

- Extraction is a set of regular expressions. It works on plain-text English invoices that follow a labelled layout and will miss other formats. The vendor name stops at the next field label, so a vendor whose name contains a word such as Total or Invoice is cut short.
- Uploads and text larger than 1 MB (`MAX_UPLOAD_BYTES`) are rejected with HTTP 413.
- PDFs and images are not parsed. A binary upload is stored as a placeholder string.
- Line items and addresses exist in the schema but are never filled in. The PO number and payment terms are only picked up when they are labelled, for example `PO Number: PO-7731` and `Payment Terms: Net 30`.
- The confidence score is the weighted share of fields found in the text. It measures completeness, not whether the values are correct.
- There is no authentication. Jobs are not separated per user.
- Failed jobs are retried (3 attempts, 1 second apart by default) with the whole job repeated. The extractor is deterministic, so retries help with transient failures such as a database outage, not with input it cannot parse.
- The Kubernetes folder only holds a placeholder README.
- The tests stub the database and queue. The full Docker Compose stack is not covered by automated tests.
