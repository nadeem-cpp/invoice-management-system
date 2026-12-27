# Path: routers/api_routers.py
"""
Purpose:
    Aggregates the feature routers under /api.
"""
from fastapi import APIRouter

from app.features.auth.routes import router as auth_router
from app.features.invoices.routes import router as invoices_router
from app.features.items.routes import router as items_router
from app.features.pdf.routes import router as pdf_router
from app.features.settings.routes import router as settings_router
from app.features.setup.routes import router as setup_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(invoices_router, prefix="/invoices", tags=["Invoices"])
api_router.include_router(items_router, prefix="/items", tags=["Items"])
api_router.include_router(pdf_router, prefix="/pdf", tags=["PDF"])
api_router.include_router(settings_router, prefix="/settings", tags=["Settings"])
api_router.include_router(setup_router, prefix="/setup", tags=["Setup"])
