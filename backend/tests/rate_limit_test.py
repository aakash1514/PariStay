"""Unit test for the rate limiter and client IP helper. No server or LLM calls needed.

Run from the backend folder:  python tests/rate_limit_test.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from starlette.requests import Request  # noqa: E402

from app.security import RateLimiter, client_ip  # noqa: E402

# Sliding window: 3 requests per 60 seconds. `now` is passed in, so no real waiting.
limiter = RateLimiter(window=60)
assert [limiter.allow("chat:1.2.3.4", 3, now=t) for t in (0, 10, 20)] == [True, True, True]
assert limiter.allow("chat:1.2.3.4", 3, now=30) is False      # 4th request inside the window -> blocked
assert limiter.allow("chat:5.6.7.8", 3, now=30) is True       # another IP has its own counter
assert limiter.allow("upload:1.2.3.4", 3, now=30) is True     # another bucket has its own counter
assert limiter.allow("chat:1.2.3.4", 3, now=60) is True       # request at t=0 left the window -> allowed
assert limiter.allow("chat:1.2.3.4", 3, now=61) is False      # t=10, 20, 60 still inside -> blocked again
print("RateLimiter: sliding window OK")


def make_request(headers: dict, host: str = "10.0.0.1") -> Request:
    scope = {"type": "http", "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
             "client": (host, 12345)}
    return Request(scope)


assert client_ip(make_request({})) == "10.0.0.1"
assert client_ip(make_request({"X-Forwarded-For": "203.0.113.7, 10.0.0.2"})) == "203.0.113.7"
print("client_ip: X-Forwarded-For and fallback OK")

print("RATE LIMIT TEST PASSED")
