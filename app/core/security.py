import hashlib
import hmac
import secrets
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import get_supabase_client

bearer_scheme = HTTPBearer(auto_error=False)


def hash_pin(pin: str) -> str:
    salt = secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{pin}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_pin(plain_pin: str, stored_hash: str) -> bool:
    if "$" not in stored_hash:
        return hmac.compare_digest(plain_pin, stored_hash)
    salt, expected = stored_hash.split("$", 1)
    actual = hashlib.sha256(f"{salt}:{plain_pin}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(actual, expected)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )

    supabase = get_supabase_client()
    try:
        response = supabase.auth.get_user(credentials.credentials)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token",
        ) from exc

    if not response or not response.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return response.user