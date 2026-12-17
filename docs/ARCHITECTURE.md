# Week 1 Day 1 Architecture

## Problem Statement
Build a production-style Document Intelligence API that ingests raw invoice documents and returns validated structured JSON (required + optional fields) plus a concise summary, using Dockerized services and Kubernetes-ready design.

## Service Flow (Phase 1)
1. Client submits invoice text/file to `api`.
2. `api` creates `job_id`, stores `QUEUED` status in Postgres.
3. `api` pushes job payload to Redis queue.
4. `worker` consumes job, performs extraction/summarization.
5. `worker` validates output against shared schema.
6. `worker` updates Postgres with `COMPLETED` or `FAILED`.
7. Client polls `GET /result/{job_id}`.

## JSON Contract (v1)
Required:
- `document_type`
- `invoice_number`
- `invoice_date`
- `vendor_name`
- `currency`
- `total_amount`

Optional:
- `due_date`
- `tax_amount`
- `line_items`
- `po_number`
- `billing_address`
- `shipping_address`
- `payment_terms`
- `confidence_score`

## Why this order
Week 1 intentionally uses a simple rules-based processor so Docker, queueing, and service boundaries are stable before model-level complexity is introduced.
