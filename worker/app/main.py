from __future__ import annotations

import logging
import time

from worker.app.db import mark_completed, mark_failed, mark_processing
from worker.app.processor import extract_invoice, make_summary
from worker.app.queue import blocking_pop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("worker")


def run_forever() -> None:
    logger.info("Worker started and waiting for jobs")
    while True:
        payload = blocking_pop(timeout=5)
        if payload is None:
            continue

        job_id = payload.get("job_id")
        text = payload.get("input_text", "")
        if not job_id:
            logger.warning("Skipping payload without job_id")
            continue

        try:
            mark_processing(job_id)
            extraction = extract_invoice(text)
            summary = make_summary(extraction)
            mark_completed(job_id, extraction.model_dump(), summary)
            logger.info("Job completed: %s", job_id)
        except Exception as exc:  # pragma: no cover - runtime protection
            logger.exception("Job failed: %s", job_id)
            mark_failed(job_id, str(exc))
            time.sleep(1)


if __name__ == "__main__":
    run_forever()
