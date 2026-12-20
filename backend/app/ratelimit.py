"""Throttling for the endpoints that verify passwords.

Password verification is deliberately expensive (~100 ms of scrypt), which makes
an unthrottled login endpoint simultaneously the cheapest CPU-exhaustion target
in the system and a credential-stuffing surface.

The bucket key is the client address as the ASGI server reports it. In production
uvicorn runs with --proxy-headers behind a Caddy that overwrites X-Forwarded-For
with the connecting peer, so request.client is the real caller: without that,
every request would carry Caddy's container address, the limit would be one
global bucket, and a single scanner would lock out an entire tournament. Nothing
here reads a client-supplied header directly — the proxy establishes the address.

The throttle lives in the app rather than the proxy so Caddy stays a stock
binary instead of an xcaddy build maintained for one plugin.
"""

from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

# Disabled only where many requests legitimately come from one address in one
# minute — the test suite. Production and dev leave it on.
limiter = Limiter(key_func=get_remote_address, enabled=settings.rate_limit_enabled)


# ------------------------------------------------------- personal access tokens
#
# Requests carrying a token are counted per token, not per address (spec
# api-tokens, Use of a token is rate limited per token): two tokens behind one
# office NAT are two budgets, and one token used from many CI runners is one.
# Applied by `auth.api_principal` rather than by a decorator, so a route that
# admits tokens is limited by declaring that it does, with nothing to remember.
# It is slowapi's own engine (`limits`) driven directly, because a slowapi
# decorator keys on the request before the credential has been looked up.

TOKEN_RATE = parse("120/minute")
_token_storage = MemoryStorage()
_token_window = MovingWindowRateLimiter(_token_storage)


def token_request_allowed(token_id: int) -> bool:
    """Count one request of the token; False once it is over its budget. Read
    from the settings at each call, so the suite can switch it on for the one
    test about it."""
    if not settings.rate_limit_enabled:
        return True
    return _token_window.hit(TOKEN_RATE, "api", str(token_id))


def reset_token_limits() -> None:
    """Forget every count; for tests, whose token ids repeat between them."""
    _token_storage.reset()
