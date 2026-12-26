# Path: features/auth/routes.py
"""
Purpose:
    Authentication routes.

What it does:
    - POST /signin checks email + password and returns a JWT access token.
"""
from fastapi import APIRouter

from app.features.auth.v1.login import login
from app.schemas.auth import LoginUser
from app.utils.core_response import core_response
from app.utils.get_curr_user import DBSession

router = APIRouter()


@router.post("/signin")
async def signin(payload: LoginUser, session: DBSession):
    return await login(payload, session)


@router.post("/signup")
async def signup():
    # Signup is disabled, as in the original app. Create accounts with app/seed/create_company.py.
    return await core_response(status_code=403, message="Signup is disabled. Contact the administrator.")
