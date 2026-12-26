import traceback

from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_config import logger
from app.models import Company
from app.schemas.company import CompanySettings, UpdateCompanySettings
from app.utils.core_response import core_response


async def update_settings(payload: UpdateCompanySettings, company: Company, session: AsyncSession):
    logger.info(f"Updating settings for company {company.id}")
    try:
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return await core_response(status_code=400, message="No settings to update")
        for field, value in changes.items():
            setattr(company, field, value)
        await session.commit()
        await session.refresh(company)
        data = CompanySettings.model_validate(company).model_dump(mode="json", by_alias=True)
        return await core_response(status_code=200, message="Company updated", data=data)
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to update company")
