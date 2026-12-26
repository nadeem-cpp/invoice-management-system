from app.models import Company
from app.schemas.company import CompanySettings
from app.utils.core_response import core_response


async def get_settings(company: Company):
    data = CompanySettings.model_validate(company).model_dump(mode="json", by_alias=True)
    return await core_response(status_code=200, message="Company found", data=data)
