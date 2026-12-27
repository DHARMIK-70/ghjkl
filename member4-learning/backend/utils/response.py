"""Common SmartMoney API envelope helpers."""

from typing import Any, Dict, Optional

from fastapi.responses import JSONResponse

from backend.utils.ist_time import utc_now_iso


def success_response(
    data: Any,
    message: str = "Request successful",
    meta: Optional[Dict[str, Any]] = None,
    status_code: int = 200,
) -> JSONResponse:
    """Build standard SmartMoney success JSONResponse."""
    payload_meta = {"as_of": utc_now_iso(), "source": "member4-learning", "demo": False}
    if meta:
        payload_meta.update(meta)
    return JSONResponse(
        status_code=status_code,
        content={
            "success": True,
            "data": data,
            "message": message,
            "meta": payload_meta,
        },
    )


def error_response(
    code: str,
    message: str,
    status_code: int = 400,
    details: Optional[Any] = None,
) -> JSONResponse:
    """Build standard SmartMoney error JSONResponse."""
    error_body: Dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error_body["details"] = details
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": error_body,
        },
    )
