# Path: utils/jwt_token.py
"""
Purpose:
    Utility for generating JSON Web Tokens (JWT).
"""
from datetime import datetime, timedelta, timezone

import jwt

from app.config import (
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,
    AUTH_ALGORITHM,
    AUTH_SECRET_KEY,
)


async def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=AUTH_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return jwt.encode({**data, "exp": expire}, AUTH_SECRET_KEY, algorithm=AUTH_ALGORITHM)
