"""Send classification to the arq worker."""

import logging

from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import get_settings

log = logging.getLogger("auradia")


async def enqueue_classify(entry_id: str) -> None:
    try:
        settings = RedisSettings.from_dsn(get_settings().redis_url)
        settings.conn_retries = 1
        redis = await create_pool(settings)
        try:
            await redis.enqueue_job("classify", entry_id)
        finally:
            await redis.aclose()
    except Exception:
        # The entry is already saved; analysis can be missed, the journal cannot.
        log.warning("could not queue entry %s", entry_id)
