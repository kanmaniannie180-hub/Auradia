import asyncio

from arq.connections import RedisSettings

from app.core.config import get_settings
from app.nlp.classify import classify_entry


async def classify(_: dict, entry_id: str) -> None:
    await asyncio.to_thread(classify_entry, entry_id)


class WorkerSettings:
    functions = [classify]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
