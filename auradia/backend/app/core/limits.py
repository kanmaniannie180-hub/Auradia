"""Request size and rate limits. Counters are per process and reset on restart."""

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

MAX_BODY = 64 * 1024
MAX_MEDIA_BODY = 3 * 1024 * 1024  # a time capsule may carry a photo and a voice note
WINDOW = 60.0
LIMITS = {"/auth/": 10, "/entries": 60, "/keepsakes": 30, "/reflections": 10, "/ripples": 30,
          "/coach": 40, "/nudges": 10}
_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def reset() -> None:
    _hits.clear()


def too_many(client: str, path: str, now: float) -> bool:
    for prefix, limit in LIMITS.items():
        if path.startswith(prefix):
            hits = _hits[(client, prefix)]
            while hits and now - hits[0] > WINDOW:
                hits.popleft()
            if len(hits) >= limit:
                return True
            hits.append(now)
    return False


async def guard(request: Request, call_next):
    length = request.headers.get("content-length", "0")
    chunked = "chunked" in request.headers.get("transfer-encoding", "")
    limit = MAX_MEDIA_BODY if request.url.path == "/keepsakes" else MAX_BODY
    if chunked or not length.isdigit() or int(length) > limit:
        return JSONResponse({"detail": "Request too large"}, status_code=413)
    client = request.client.host if request.client else "unknown"
    if request.method == "POST" and too_many(client, request.url.path, time.monotonic()):
        return JSONResponse(
            {"detail": "Too many requests. Wait a minute and try again."},
            status_code=429,
            headers={"Retry-After": "60"},
        )
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
