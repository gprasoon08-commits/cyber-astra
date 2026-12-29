"""Validate and query fixed providers without navigating to, or resolving, the input."""
import asyncio
import hashlib
import re
import time
from collections import OrderedDict, deque
from urllib.parse import urlsplit

import httpx

from . import safe_browsing, virustotal
from .schemas import Evidence, Finding, Status

# Only simple public links. Never strip secrets and present a different URL as checked.
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
PRIVATE = {"localhost", "local", "internal", "intranet", "invalid", "home", "test",
           "corp", "lan", "onion", "arpa", "localdomain", "private"}
SENSITIVE = re.compile(r"token|secret|session|password|passwd|reset|auth|invite|magic|otp|api-key|apikey|signature|credential|bearer|private|recover|unsubscribe|verify-email|(?:^|[-./])(?:key|sid|jwt|code|pin|pwd|sig|sso|ticket|access|uid|user|email|account-id)(?:$|[-./])")


def validate(url):
    if not re.fullmatch(r"https?://[a-z0-9.-]+(?:/[a-z0-9._/-]*)?", url, re.I | re.ASCII):
        raise ValueError()
    parts = urlsplit(url)
    host = parts.hostname
    if not host or len(host) > 253 or len(url) > 1800:
        raise ValueError()
    labels = host.split(".")
    if (len(labels) < 2 or not re.fullmatch("[a-z]{2,24}", labels[-1])
            or labels[-1] == "example" or set(labels) & PRIVATE or any(not LABEL.fullmatch(x) for x in labels)
            or host.endswith((".nip.io", ".sslip.io", ".localtest.me", ".lvh.me"))
            or SENSITIVE.search(url.lower()) or re.search(r"\d{5}|[\w-]{21}", url)
            or any(re.search("[a-zA-Z]", part) and re.search("[0-9]", part) and len(part) >= 10
                   for part in re.split("[./]", url))
            or any(segment in (".", "..") for segment in parts.path.split("/"))):
        raise ValueError()
    # Mask all subdomains and paths in conversation history.
    return parts.scheme + "://" + ("…." if len(labels) > 2 else "") + ".".join(labels[-2:]) + ("/…" if parts.path else "")


async def fetch(request):
    # Using HTTPX's transport avoids URL-bearing client access logs and automatic
    # redirects. Even a reversible base64 identifier must stay out of logs.
    async with asyncio.timeout(6):
        async with httpx.AsyncHTTPTransport(retries=0, trust_env=False) as transport:
            response = await transport.handle_async_request(request)
            try:
                if response.status_code == 200:
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 4_000_000:
                            raise ValueError()
                    return httpx.Response(200, content=bytes(body))
                return response
            finally:
                await response.aclose()


class Reputation:
    def __init__(self):
        self.cache = OrderedDict()
        self.backoff = {}
        self.calls = deque()
        self.lock = asyncio.Lock()

    @staticmethod
    def key(provider, url, key):
        return (provider.NAME, hashlib.sha256((key + "\0" + url).encode()).digest())

    async def query(self, provider, url, key):
        def unavailable(reason):
            return Finding(provider=provider.NAME, status=Status.DOWN, error=reason)

        if not key:
            return unavailable("NOT_CONFIGURED")
        cache_key = self.key(provider, url, key)
        now = time.monotonic()
        for k, (expiry, _) in list(self.cache.items()):
            if expiry <= now:
                del self.cache[k]
        if cache_key in self.cache:
            return self.cache[cache_key][1]
        if self.backoff.get(provider.NAME, 0) > now:
            return unavailable("RATE_LIMITED")
        if len(self.cache) >= 256:
            return unavailable("CACHE_FULL")
        if provider is virustotal:
            while self.calls and self.calls[0] <= now - 60:
                self.calls.popleft()
            if len(self.calls) >= 4:
                return unavailable("RATE_LIMITED")
            self.calls.append(now)
        try:
            result = await fetch(provider.request(url, key))
            code = result.status_code
            if code == 429:
                delay = result.headers.get("retry-after", "")
                seconds = int(delay) if re.fullmatch("[0-9]{1,8}", delay) else 60
                self.backoff[provider.NAME] = time.monotonic() + max(60, seconds)
                return unavailable("RATE_LIMITED")
            if code in (401, 403):
                return unavailable("ACCESS_DENIED")
            if code == 404 and provider is virustotal:
                finding, ttl = Finding(provider=provider.NAME, status=Status.UNKNOWN,
                                       report_available=False), 60
            elif code != 200:
                return unavailable("PROVIDER_ERROR")
            else:
                payload = result.json()
                if not isinstance(payload, dict) or "error" in payload:
                    raise ValueError()
                if provider is safe_browsing and any(
                    row.get("url") != url for row in payload.get("threats", [])
                ):
                    raise ValueError()
                finding, ttl = provider.parse(payload)
            self.cache[cache_key] = (time.monotonic() + ttl, finding)
            return finding
        except (httpx.TimeoutException, TimeoutError):
            return unavailable("TIMEOUT")
        except httpx.HTTPError:
            return unavailable("NETWORK_ERROR")
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError, RecursionError):
            return unavailable("INVALID_REPORT")

    async def lookup(self, data, settings):
        masked = validate(data.message)
        if data.consent is not True:
            raise PermissionError()
        async with asyncio.timeout(8), self.lock:
            providers = [(virustotal, settings.vt_key.get_secret_value())]
            if settings.browsing_key.get_secret_value():
                providers.append((safe_browsing, settings.browsing_key.get_secret_value()))
            results = await asyncio.gather(*(self.query(p, data.message, k) for p, k in providers))
        statuses = {item.status for item in results}
        status = next(s for s in (Status.MALICIOUS, Status.SUSPICIOUS, Status.NONE,
                                  Status.UNKNOWN, Status.DOWN) if s in statuses)
        now = time.monotonic()
        lifetime = min([180] + [self.cache[self.key(p, data.message, k)][0] - now
                                for p, k in providers if self.key(p, data.message, k) in self.cache])
        return masked, Evidence(status=status, findings=results, valid_for=max(0, lifetime))


service = Reputation()
