from __future__ import annotations

import logging
import time
from typing import Callable

from worker.app.config import MAX_ATTEMPTS, RETRY_DELAY_SECONDS
from worker.app.db import mark_completed, mark_failed, mark_processing
from worker.app.processor import extract_invoice, make_summary

logger = logging.getLogger("worker")


def process_job(
    job_id: str,
    text: str,
    max_attempts: int = MAX_ATTEMPTS,
    delay: float = RETRY_DELAY_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Run one job, retrying on any error. Returns True if it completed."""
    for attempt in range(1, max_attempts + 1):
        try:
            mark_processing(job_id)
            extraction = extract_invoice(text)
            summary = make_summary(extraction)
            mark_completed(job_id, extraction.model_dump(), summary)
            logger.info("Job completed: %s (attempt %d)", job_id, attempt)
            return True
        except Exception as exc:
            logger.warning("Job %s failed on attempt %d of %d: %s", job_id, attempt, max_attempts, exc)
            if attempt == max_attempts:
                mark_failed(job_id, f"{exc} (after {attempt} attempts)")
                return False
            sleep(delay)
    return False
