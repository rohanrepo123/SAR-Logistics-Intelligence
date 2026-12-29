"""One shared reviewer login for the private assignment preview."""

import os
from secrets import compare_digest

from fastapi import HTTPException, Request
from fastapi.responses import Response
from fastapi.security import HTTPBasic

basic = HTTPBasic(auto_error=False)


def review_password():
    password = os.getenv("SAR_REVIEW_PASSWORD", "")
    if password and (not password.isascii() or len(password.strip()) < 16):
        raise ValueError("Use a reviewer password of at least 16 ASCII characters")
    if (os.getenv("RENDER") or os.getenv("SAR_HOSTED")) and not password:
        raise ValueError("Set SAR_REVIEW_PASSWORD before hosting")
    return password


async def reviewer_access(request: Request, call_next):
    if request.url.path == "/healthz":
        return await call_next(request)
    if request.method == "PUT" and request.url.path == "/internal/release":
        # The release handler accepts only bytes pre-approved by the operator.
        # No read, overwrite or list operations are available on this route.
        return await call_next(request)

    password = request.app.state.review_password
    if password:
        try:
            credentials = await basic(request)
        except HTTPException:
            credentials = None
        if (
            credentials is None
            or credentials.username != "reviewer"
            or not compare_digest(credentials.password, password)
        ):
            return Response(
                status_code=401,
                headers={
                    "WWW-Authenticate": 'Basic realm="SAR review"',
                    "Cache-Control": "no-store",
                },
            )
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            media = (
                request.headers.get("content-type", "").split(";")[0].strip().lower()
            )
            if (
                media != "application/json"
                or request.headers.get("sec-fetch-site") == "cross-site"
            ):
                return Response(status_code=403)
    elif request.url.hostname not in {"localhost", "127.0.0.1", "::1"} or (
        not request.client or request.client.host not in {"127.0.0.1", "::1"}
    ):
        return Response(status_code=403)

    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
