import base64
import hashlib
import hmac
import secrets
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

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


def hash_token(raw_token: str) -> str:
    """One-way SHA-256 hash of a high-entropy opaque session token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_invite_code() -> str:
    """Generate a readable invite code such as SPARK-7K4M-9P2Q."""
    p1 = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(4))
    p2 = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(4))
    return f"SPARK-{p1}-{p2}"


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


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
