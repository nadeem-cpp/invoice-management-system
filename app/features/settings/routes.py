# Path: features/settings/routes.py
"""
Purpose:
    Company profile routes (name, contacts, address, logo).
"""
from fastapi import APIRouter

from app.features.settings.v1.get_settings import get_settings
from app.features.settings.v1.update_settings import update_settings
from app.schemas.company import UpdateCompanySettings
from app.utils.get_curr_user import CurrentCompany, DBSession

router = APIRouter()


@router.get("")
async def read_settings(company: CurrentCompany):
    return await get_settings(company)


@router.put("")
async def write_settings(payload: UpdateCompanySettings, company: CurrentCompany, session: DBSession):
    return await update_settings(payload, company, session)
