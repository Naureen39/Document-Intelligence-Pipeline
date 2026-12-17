from __future__ import annotations

import json
from typing import Any

import psycopg
from psycopg.rows import dict_row

from api.app.config import postgres_dsn


def get_conn() -> psycopg.Connection:
    return psycopg.connect(postgres_dsn(), autocommit=True)


def init_db() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        status TEXT NOT NULL,
        input_text TEXT NOT NULL,
        result_json JSONB,
        summary TEXT,
        error TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(ddl)


def create_job(job_id: str, input_text: str) -> None:
    sql = """
    INSERT INTO jobs (id, status, input_text)
    VALUES (%s, 'QUEUED', %s);
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (job_id, input_text))


def get_job(job_id: str) -> dict[str, Any] | None:
    sql = "SELECT * FROM jobs WHERE id = %s;"
    with get_conn() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, (job_id,))
        row = cur.fetchone()
    if not row:
        return None

    if isinstance(row.get("result_json"), str):
        row["result_json"] = json.loads(row["result_json"])
    return row
