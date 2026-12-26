import math
import traceback

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_config import logger
from app.models import Invoice
from app.schemas.invoice import InvoiceSummary
from app.utils.core_response import core_response


async def list_invoices(session: AsyncSession, company_id: int, page: int, limit: int, name: str | None):
    try:
        filters = [Invoice.company_id == company_id]
        if name:
            # Escape LIKE wildcards so "50%" or "A_B" match literally.
            term = name.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            filters.append(Invoice.name.ilike(f"%{term}%", escape="\\"))

        total = await session.scalar(select(func.count()).select_from(Invoice).where(*filters))
        rows = await session.scalars(
            select(Invoice).where(*filters).order_by(Invoice.id.desc()).limit(limit).offset((page - 1) * limit)
        )
        invoices = [InvoiceSummary.model_validate(r).model_dump(mode="json", by_alias=True) for r in rows]
        return await core_response(
            status_code=200,
            message="Invoices found",
            data={
                "invoices": invoices,
                "totalPages": math.ceil((total or 0) / limit),
                "currentPage": page,
                "total": total or 0,
            },
        )
    except Exception as e:
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to retrieve invoices")
