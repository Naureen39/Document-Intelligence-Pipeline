from __future__ import annotations

import json

import redis

from worker.app.config import QUEUE_NAME, REDIS_HOST, REDIS_PORT


_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


def blocking_pop(timeout: int = 0) -> dict | None:
    item = _client.blpop(QUEUE_NAME, timeout=timeout)
    if item is None:
        return None
    _, raw_payload = item
    return json.loads(raw_payload)
