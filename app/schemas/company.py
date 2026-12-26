# Path: schemas/company.py
from pydantic import EmailStr, Field

from app.schemas.base import CamelModel, NonBlankStr

# ~2 MB image as a base64 data URL
MAX_LOGO_CHARS = 2_800_000


class CompanySettings(CamelModel):
    name: str
    email: EmailStr
    address: str
    contacts: list[str]
    logo: str | None = None


class UpdateCompanySettings(CamelModel):
    name: NonBlankStr | None = None
    address: str | None = Field(default=None, max_length=500)
    contacts: list[str] | None = Field(default=None, max_length=5)
    logo: str | None = Field(default=None, max_length=MAX_LOGO_CHARS)
