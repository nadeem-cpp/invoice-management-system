# Path: utils/core_response.py
"""
Purpose:
    Provides a standardized way to format API responses.

What it does:
    - Wraps data in a consistent JSON structure containing 'message', 'success', and 'data' fields.
    - Automatically sets the 'success' flag based on the HTTP status code.
    - Returns a FastAPI JSONResponse object.
"""
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


async def core_response(
    message: str,
    status_code: int,
    data: dict | list | None = None,
):
    response_dict = {
        "message": message,
        "success": 1 if 200 <= status_code < 300 else 0,
        "data": jsonable_encoder(data),
    }
    return JSONResponse(status_code=status_code, content=response_dict)
