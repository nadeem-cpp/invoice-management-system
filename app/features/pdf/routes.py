# Path: features/pdf/routes.py
"""
Purpose:
    GET /api/pdf?id=<invoice id> renders an invoice as a PDF.
"""
from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response

from app.features.invoices.v1.common import find_company_invoice
from app.features.pdf.v1.invoice_pdf import build_invoice_pdf
from app.utils.core_response import core_response
from app.utils.get_curr_user import CurrentCompany, DBSession

router = APIRouter()


@router.get("")
async def invoice_pdf(company: CurrentCompany, session: DBSession, id: int = Query(..., ge=1)):
    invoice = await find_company_invoice(session, company.id, id)
    if invoice is None:
        return await core_response(status_code=404, message="Invoice not found")
    pdf_bytes = await run_in_threadpool(build_invoice_pdf, invoice, company)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="invoice-{invoice.id}.pdf"'},
    )
