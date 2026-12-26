# Path: utils/get_curr_user.py
"""
Purpose:
    Authenticates the company behind each API request.

What it does:
    - Reads the Authorization: Bearer <token> header.
    - Decodes the JWT and loads the Company from SQLite.
    - Raises 401 on any failure. Replaces the Next.js middleware that injected X-User-Id.
"""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import AUTH_ALGORITHM, AUTH_SECRET_KEY
from app.db.db import get_session
from app.models import Company

_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_company(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Company:
    if credentials is None:
        raise _unauthorized("Not authenticated.")
    try:
        payload = jwt.decode(credentials.credentials, AUTH_SECRET_KEY, algorithms=[AUTH_ALGORITHM])
    except ExpiredSignatureError:
        raise _unauthorized("Token has expired.")
    except InvalidTokenError:
        raise _unauthorized()

    try:
        company_id = int(payload.get("id"))
    except (TypeError, ValueError):
        raise _unauthorized()

    company = await session.get(Company, company_id)
    if company is None:
        raise _unauthorized("Company does not exist.")
    return company


CurrentCompany = Annotated[Company, Depends(get_current_company)]
DBSession = Annotated[AsyncSession, Depends(get_session)]
