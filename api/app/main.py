from __future__ import annotations

from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from api.app.db import create_job, get_job, init_db
from api.app.queue import enqueue
from shared.schemas import JobCreateResponse, JobResultResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Document Intelligence API", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest", response_model=JobCreateResponse)
async def ingest(raw_text: str | None = Form(default=None), file: UploadFile | None = File(default=None)) -> JobCreateResponse:
    if not raw_text and not file:
        raise HTTPException(status_code=400, detail="Provide raw_text or file")

    input_text = raw_text or ""
    if file:
        content = await file.read()
        if not input_text:
            input_text = content.decode("utf-8", errors="ignore").strip()
        if not input_text:
            input_text = f"BINARY_FILE:{file.filename};SIZE={len(content)}"

    job_id = str(uuid4())
    create_job(job_id, input_text)
    enqueue({"job_id": job_id, "input_text": input_text})

    return JobCreateResponse(job_id=job_id, status="QUEUED")


@app.get("/result/{job_id}", response_model=JobResultResponse)
def result(job_id: str) -> JobResultResponse:
    row = get_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResultResponse(
        job_id=row["id"],
        status=row["status"],
        summary=row.get("summary"),
        extraction=row.get("result_json"),
        error=row.get("error"),
    )
