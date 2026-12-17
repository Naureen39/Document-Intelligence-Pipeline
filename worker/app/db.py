from __future__ import annotations

import json

import psycopg

from worker.app.config import postgres_dsn


def get_conn() -> psycopg.Connection:
    return psycopg.connect(postgres_dsn(), autocommit=True)


def mark_processing(job_id: str) -> None:
    sql = """
    UPDATE jobs
    SET status = 'PROCESSING', updated_at = NOW()
    WHERE id = %s;
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (job_id,))


def mark_completed(job_id: str, result_json: dict, summary: str) -> None:
    sql = """
    UPDATE jobs
    SET status = 'COMPLETED', result_json = %s, summary = %s, updated_at = NOW()
    WHERE id = %s;
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (json.dumps(result_json), summary, job_id))


def mark_failed(job_id: str, error: str) -> None:
    sql = """
    UPDATE jobs
    SET status = 'FAILED', error = %s, updated_at = NOW()
    WHERE id = %s;
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (error, job_id))
