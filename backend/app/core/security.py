import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# Argon2id: slow and memory-hard on purpose. Defends low-entropy user
# passwords against offline brute-force if the password_hash column ever
# leaked. Tuning (time_cost/memory_cost) can be raised later without
# invalidating existing hashes — argon2-cffi encodes its parameters in the
# hash string itself and re-hashes transparently on next login if needed.
_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def generate_opaque_token() -> str:
    """A high-entropy, URL-safe random token — the raw session/reset token.

    This is what gets set in the browser's cookie or emailed to the user.
    It is never stored anywhere; only its hash (below) is persisted.
    """
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Fast, deterministic hash for high-entropy tokens (sessions, auth tokens).

    Deliberately NOT Argon2id — see module docstring. SHA-256 here is about
    not storing a directly-usable secret at rest, not about slowing down
    guessing (guessing a random 256-bit token isn't a realistic attack).
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
