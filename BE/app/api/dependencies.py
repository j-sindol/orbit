# app/api/dependencies.py
from fastapi import Header, HTTPException

from app.core.security import decode_access_token


def get_current_user_id(
    authorization: str | None = Header(default=None),
) -> int:
    """
    Authorization: Bearer <access_token>
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing access token")

    token = authorization.replace("Bearer ", "", 1)

    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid access token")

    return user_id
