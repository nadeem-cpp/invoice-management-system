# Path: features/setup/routes.py
"""
Purpose:
    First-run setup: creates the company account on a fresh install.

What it does:
    - GET  /api/setup  -> {"needsSetup": true} while no company exists.
    - POST /api/setup  -> creates the first company and logs it in. Refused (409) once any
      company exists, so this can't be used to add accounts later; signup stays disabled.
"""
import asyncio

from fastapi import APIRouter
from pydantic import EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import pwd_context
from app.logging_config import logger
from app.models import Company
from app.schemas.base import CamelModel, NonBlankStr
from app.utils.core_response import core_response
from app.utils.get_curr_user import DBSession
from app.utils.jwt_token import create_access_token

router = APIRouter()

# Two setup requests at the same moment must not both create a company.
_setup_lock = asyncio.Lock()


class SetupCompany(CamelModel):
    name: NonBlankStr
    address: str = Field(default="", max_length=500)
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    phone: str = Field(default="", max_length=30)


async def _company_count(session: AsyncSession) -> int:
    return await session.scalar(select(func.count(Company.id))) or 0


@router.get("")
async def setup_status(session: DBSession):
    return await core_response(
        status_code=200, message="OK", data={"needsSetup": await _company_count(session) == 0}
    )


@router.post("")
async def run_setup(payload: SetupCompany, session: DBSession):
    async with _setup_lock:
        if await _company_count(session) > 0:
            return await core_response(status_code=409, message="Setup is already done. Please log in.")

        company = Company(
            name=payload.name,
            address=payload.address.strip(),
            email=str(payload.email).lower(),
            contacts=[payload.phone.strip(), ""],
            password=pwd_context.hash(payload.password),
        )
        session.add(company)
        await session.commit()

    logger.info(f"Setup created company id={company.id}")
    token = await create_access_token({"id": str(company.id), "email": company.email})
    return await core_response(
        status_code=201,
        message="Company created",
        data={
            "access_token": token,
            "token_type": "bearer",
            "company": {"id": company.id, "name": company.name, "email": company.email},
        },
    )
