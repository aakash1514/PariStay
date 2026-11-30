"""Simple API protection: a shared API key and an in-memory rate limiter per client IP.

Used as FastAPI dependencies in main.py. /health and /docs stay open.
"""
import logging
import secrets
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

from app.config import APP_API_KEY

logger = logging.getLogger(__name__)

if not APP_API_KEY:
    logger.warning("APP_API_KEY is empty, so the API key check is OFF. Use this only for local development.")


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Reject requests without the right X-API-Key header (401). Skipped when APP_API_KEY is empty."""
    if not APP_API_KEY:
        return
    # compare_digest takes the same time whether the first or last character is wrong (no timing hints).
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), APP_API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key. Send it in the X-API-Key header.")


class RateLimiter:
    """Sliding-window limiter: at most `limit` requests per key in the last `window` seconds.

    State is per-process memory: it resets on restart and is not shared between processes.
    That is fine for one free Render instance; production would keep the counters in Redis.
    """

    def __init__(self, window: float = 60.0):
        self.window = window
        self.hits: dict[str, deque] = defaultdict(deque)  # key -> timestamps of recent requests

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        recent = self.hits[key]
        while recent and recent[0] <= now - self.window:  # forget requests older than the window
            recent.popleft()
        if len(recent) >= limit:
            return False
        recent.append(now)
        return True


_limiter = RateLimiter()


def client_ip(request: Request) -> str:
    """Client IP for rate limiting.

    On a public Render web service, Cloudflare sits in front and sets CF-Connecting-IP to the real client IP.
    A client cannot fake it: Cloudflare rejects public requests that already carry this header (403).
    X-Forwarded-For is NOT used: proxies append to it, so the first value is whatever the client sent,
    and the last value can be a proxy's IP rather than the client's.
    Without the header (local development), use the direct connection's IP.
    Note: only trust CF-Connecting-IP when the server is reached through Cloudflare (true for Render's
    public URL); a server exposed directly could receive a faked value.
    """
    cf_ip = request.headers.get("cf-connecting-ip")
    if cf_ip:
        return cf_ip.strip()
    return request.client.host if request.client else "unknown"


def rate_limit(bucket: str, limit: int):
    """Build a dependency that allows `limit` requests per minute per client IP for this bucket."""

    def check(request: Request) -> None:
        if not _limiter.allow(f"{bucket}:{client_ip(request)}", limit):
            raise HTTPException(
                status_code=429,
                detail=f"Too many requests (limit {limit} per minute). Please wait a minute and try again.",
            )

    return check
