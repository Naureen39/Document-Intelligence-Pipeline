# Architecture

## Purpose

Accept invoice text or a text file, process it in the background, and return validated structured JSON with a short summary. The API stays fast because extraction runs in a separate worker, behind a queue.

## Components

| Component | Role |
|---|---|
| `api` | FastAPI app. Validates input, writes the job row, enqueues the work, serves results and the job list |
| `worker` | Pops jobs from Redis, extracts fields, saves the outcome. Retries a job before marking it failed |
| `shared` | Pydantic models used by both services |
| `redis` | Job queue (`RPUSH` and `BLPOP`) |
| `postgres` | Job state, input text, result JSON, summary and error |

## Flow

1. The client sends `raw_text` or a file to `POST /ingest`. Empty input returns 400, input over `MAX_UPLOAD_BYTES` returns 413.
2. The API creates a job id, stores the row as `QUEUED` and pushes the job onto the queue.
3. The worker pops the job and sets it to `PROCESSING`.
4. The worker extracts the fields, builds the summary and validates them against the shared schema.
5. The worker stores the result and sets `COMPLETED`. If an attempt raises an error it waits `RETRY_DELAY_SECONDS` and tries again, up to `MAX_ATTEMPTS`. After the last attempt the job is `FAILED` and the error is stored.
6. The client reads `GET /result/{job_id}`, or lists recent jobs with `GET /jobs`.

## Job states

`QUEUED` then `PROCESSING` then `COMPLETED` or `FAILED`.

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | `docintel`, `docintel`, `docintel`, `postgres`, `5432` | api, worker |
| `REDIS_HOST`, `REDIS_PORT`, `QUEUE_NAME` | `redis`, `6379`, `doc_jobs` | api, worker |
| `MAX_UPLOAD_BYTES` | `1000000` | api |
| `MAX_ATTEMPTS`, `RETRY_DELAY_SECONDS` | `3`, `1` | worker |

The defaults are for local development only. Set real credentials in `.env` for anything else.

## JSON contract

Required: `document_type`, `invoice_number`, `invoice_date`, `vendor_name`, `currency`, `total_amount`.

Optional: `due_date`, `tax_amount`, `po_number`, `payment_terms`, `confidence_score`. The schema also defines `line_items`, `billing_address` and `shipping_address`, which the extractor does not fill in yet.

When a required field is not found the extractor uses `UNKNOWN`, `1970-01-01`, `UNKNOWN_VENDOR`, `USD` or `0.0`.

## Confidence score

The score is the sum of weights for the fields that were found: invoice number, date, vendor, currency and total at 0.15 each, due date at 0.10, and tax, PO number and payment terms at 0.05 each. It measures how complete the extraction is, not whether the values are correct.

## Design choices

- **Queue between API and worker.** A slow or failing extraction never blocks a request.
- **Postgres holds the truth.** Job state survives a worker restart. Redis only carries work.
- **Rules before models.** The extractor is a set of regular expressions, which keeps behaviour easy to test and the service boundaries stable. A model-based extractor can replace `worker/app/processor.py` without changing the API.

## Known gaps

No authentication, no per-user job separation, no PDF or image parsing, and no automated test of the full Docker Compose stack.
