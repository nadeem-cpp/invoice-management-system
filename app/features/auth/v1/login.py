# Path: features/auth/v1/login.py
"""
Purpose:
    Implements company login.

What it does:
    - Looks up the company by email and verifies the Argon2 password hash.
    - Rehashes the password when Argon2 parameters have changed.
    - Returns a JWT access token plus the public company profile.
"""
import traceback

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import pwd_context
from app.logging_config import logger
from app.models import Company
from app.schemas.auth import LoginUser
from app.utils.core_response import core_response
from app.utils.jwt_token import create_access_token


async def authenticate_company(session: AsyncSession, email: str, password: str) -> Company | None:
    company = await session.scalar(select(Company).where(Company.email == email.lower()))
    if company is None:
        logger.warning(f"Company not found: {email}")
        return None
    if not pwd_context.verify(password, company.password):
        return None
    if pwd_context.needs_rehash(company.password):
        company.password = pwd_context.hash(password)
        await session.commit()
    return company


async def login(payload: LoginUser, session: AsyncSession):
    logger.info(f"Logging in {payload.email}")
    try:
        company = await authenticate_company(session, payload.email, payload.password)
        if company is None:
            return await core_response(status_code=401, message="Invalid email or password")

        token = await create_access_token({"id": str(company.id), "email": company.email})
        return await core_response(
            status_code=200,
            message="Login successful",
            data={
                "access_token": token,
                "token_type": "bearer",
                "company": {"id": company.id, "name": company.name, "email": company.email},
            },
        )
    except Exception as e:
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Internal server error")
