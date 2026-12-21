from __future__ import annotations

import logging

from worker.app.jobs import process_job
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

        process_job(job_id, text)


if __name__ == "__main__":
    run_forever()
