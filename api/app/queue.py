from __future__ import annotations

import json

import redis

from api.app.config import QUEUE_NAME, REDIS_HOST, REDIS_PORT


_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


def enqueue(job_payload: dict) -> None:
    _client.rpush(QUEUE_NAME, json.dumps(job_payload))
