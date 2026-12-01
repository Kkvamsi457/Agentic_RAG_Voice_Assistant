"""Password hashing and signed JWT primitives."""
import hashlib
import hmac
import secrets
from datetime import datetime, timezone
import jwt
from .config import TOKEN_TTL, SECRET

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        310_000,
    )
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt, expected = stored.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            bytes.fromhex(salt),
            310_000,
        ).hex()

        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _issue_token(user: dict) -> str:
    """Create a standards-compliant JWT signed with HS256."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["_id"]),
        "username": user["username"],
        "role_id": str(user["role_id"]),
        "role_code": user["role_code"],
        "iat": int(now.timestamp()),
        "exp": int(now.timestamp()) + TOKEN_TTL,
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


def _decode_token(token: str):
    """Verify signature, algorithm, required claims and token expiry."""
    if not SECRET:
        return None

    try:
        payload = jwt.decode(
            token,
            SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        if not isinstance(payload.get("sub"), str):
            return None
        return payload
    except (jwt.InvalidTokenError, TypeError, ValueError):
        return None

