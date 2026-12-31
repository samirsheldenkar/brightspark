import base64
import hashlib
import hmac
import ipaddress
import secrets
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

from app.config import INSECURE_APP_PASSWORDS, INSECURE_PARENT_PINS, settings

_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def hash_secret(plain: str) -> str:
    """Hash a password or PIN with per-secret random salt using stdlib scrypt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        plain.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    hash_b64 = base64.b64encode(digest).decode("ascii")
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt_b64}${hash_b64}"


def verify_secret(candidate: str, stored_hash: str) -> bool:
    """Constant-time verification of a password or PIN against a stored scrypt hash."""
    if not candidate or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
        salt = base64.b64decode(parts[4].encode("ascii"))
        expected = base64.b64decode(parts[5].encode("ascii"))
        derived = hashlib.scrypt(
            candidate.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(derived, expected)


_DUMMY_HASH: str | None = None


def burn_secret_check(candidate: str) -> None:
    """Spend the same scrypt work as a real check so unknown emails are not faster to reject."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_secret(secrets.token_urlsafe(16))
    verify_secret(candidate or "x", _DUMMY_HASH)


def hash_token(raw_token: str) -> str:
    """One-way SHA-256 hash of a high-entropy opaque session token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_invite_code() -> str:
    """Generate a readable invite code such as SPARK-7K4M-9P2Q."""
    p1 = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(4))
    p2 = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(4))
    return f"SPARK-{p1}-{p2}"


def _parse_networks(raw: str) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    nets = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            nets.append(ipaddress.ip_network(part, strict=False))
        except ValueError:
            continue
    return nets


def _is_trusted(host: str, nets: list) -> bool:
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(addr in net for net in nets)


def client_key(request: Request) -> str:
    """Client IP, unwrapping X-Forwarded-For only when the peer is a configured trusted proxy."""
    peer = request.client.host if request.client else "unknown"
    nets = _parse_networks(settings.trusted_proxies)
    if not nets or not _is_trusted(peer, nets):
        return peer
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    # Walk from the nearest hop outward; the first untrusted address is the real client.
    for hop in reversed(hops):
        if not _is_trusted(hop, nets):
            return hop
    return hops[0] if hops else peer


def request_is_https(request: Request) -> bool:
    if settings.session_cookie_secure is not None:
        return settings.session_cookie_secure
    if request.url.scheme == "https":
        return True
    peer = request.client.host if request.client else ""
    nets = _parse_networks(settings.trusted_proxies)
    if nets and not _is_trusted(peer, nets):
        return False
    proto = request.headers.get("x-forwarded-proto", "")
    return proto.split(",")[0].strip().lower() == "https"


def password_problem(password: str) -> str | None:
    if len(password) < 6 or password.lower() in INSECURE_APP_PASSWORDS:
        return "Choose a stronger password (at least 6 characters, not a common default)."
    return None


def pin_problem(pin: str) -> str | None:
    if len(pin) < 4 or pin in INSECURE_PARENT_PINS:
        return "Choose a private Parent PIN (at least 4 characters, not 1234 or 0000)."
    return None


class SlidingWindowLimiter:
    """In-memory per-key request limiter (single-process deployment)."""

    def __init__(self, limit: int, window_seconds: float) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> float | None:
        """Record a hit; return seconds to wait if the limit is exceeded, else None."""
        now = time.monotonic()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return max(0.0, self.window - (now - hits[0]))
            hits.append(now)
            return None


class PinGuard:
    """Counts failed PIN attempts per client and locks the client out after too many."""

    def __init__(self, max_failures: int, lockout_seconds: float) -> None:
        self.max_failures = max_failures
        self.lockout = lockout_seconds
        self._failures: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def retry_after(self, key: str) -> float | None:
        with self._lock:
            until = self._locked_until.get(key)
            if until is None:
                return None
            remaining = until - time.monotonic()
            if remaining <= 0:
                self._locked_until.pop(key, None)
                return None
            return remaining

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            recent = [t for t in self._failures.get(key, []) if now - t < self.lockout]
            recent.append(now)
            if len(recent) >= self.max_failures:
                self._locked_until[key] = now + self.lockout
                recent = []
            self._failures[key] = recent

    def record_success(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)


class LoginThrottle:
    """Sign-in lockouts keyed three ways so one client cannot lock out everyone behind a shared IP.

    - identifier + IP: the tight limit a normal user hits after mistyping.
    - IP alone: a looser cap on one client spraying many identifiers.
    - identifier alone: a loose cap on one account being guessed from many IPs.
    Success only clears the identifier + IP counter, so a valid login cannot reset the wider caps.
    """

    def __init__(
        self,
        pair_max: int,
        ip_max: int,
        identifier_max: int,
        lockout_seconds: float,
    ) -> None:
        self.pair = PinGuard(pair_max, lockout_seconds)
        self.ip = PinGuard(ip_max, lockout_seconds)
        self.identifier = PinGuard(identifier_max, lockout_seconds)

    @staticmethod
    def _keys(ip: str, identifier: str) -> tuple[str, str, str]:
        ident = identifier.strip().lower() or "*"
        return f"{ident}|{ip}", ip, ident

    def retry_after(self, ip: str, identifier: str) -> float | None:
        pair_key, ip_key, ident_key = self._keys(ip, identifier)
        waits = [
            w
            for w in (
                self.pair.retry_after(pair_key),
                self.ip.retry_after(ip_key),
                self.identifier.retry_after(ident_key),
            )
            if w is not None
        ]
        return max(waits) if waits else None

    def record_failure(self, ip: str, identifier: str) -> None:
        pair_key, ip_key, ident_key = self._keys(ip, identifier)
        self.pair.record_failure(pair_key)
        self.ip.record_failure(ip_key)
        self.identifier.record_failure(ident_key)

    def record_success(self, ip: str, identifier: str) -> None:
        pair_key, _, _ = self._keys(ip, identifier)
        self.pair.record_success(pair_key)

class TokenStore:
    """Short-lived opaque parent session tokens, kept in memory (lost on restart by design)."""

    def __init__(self, ttl_seconds: float) -> None:
        self.ttl = ttl_seconds
        self._tokens: dict[str, float] = {}
        self._lock = threading.Lock()

    def issue(self) -> str:
        token = secrets.token_urlsafe(32)
        now = time.monotonic()
        with self._lock:
            self._tokens = {t: exp for t, exp in self._tokens.items() if exp > now}
            self._tokens[token] = now + self.ttl
        return token

    def is_valid(self, token: str) -> bool:
        now = time.monotonic()
        with self._lock:
            for known, exp in list(self._tokens.items()):
                if exp <= now:
                    self._tokens.pop(known, None)
                    continue
                if hmac.compare_digest(known, token):
                    return True
        return False

    def revoke(self, token: str) -> None:
        with self._lock:
            self._tokens.pop(token, None)


def pin_matches(candidate: str, expected: str) -> bool:
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def raise_too_many(retry_after: float, detail: str) -> None:
    raise HTTPException(
        status_code=429,
        detail=detail,
        headers={"Retry-After": str(max(1, int(retry_after + 0.999)))},
    )
