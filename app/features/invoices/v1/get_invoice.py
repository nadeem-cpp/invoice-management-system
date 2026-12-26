from sqlalchemy.ext.asyncio import AsyncSession

from app.features.invoices.v1.common import find_company_invoice
from app.schemas.invoice import InvoiceDetail
from app.utils.core_response import core_response


async def get_invoice(session: AsyncSession, company_id: int, invoice_id: int):
    invoice = await find_company_invoice(session, company_id, invoice_id)
    if invoice is None:
        return await core_response(status_code=404, message="Invoice not found")
    data = InvoiceDetail.model_validate(invoice).model_dump(mode="json", by_alias=True)
    return await core_response(status_code=200, message="Invoice found", data={"invoice": data})
