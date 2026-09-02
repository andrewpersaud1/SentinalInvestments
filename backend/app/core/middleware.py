import uuid
from collections.abc import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_HEADER = "x-sentinel-client"


async def csrf_protection_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Rejects cross-site form/fetch submissions that ride on the session cookie.

    Auth is cookie-based (see auth_service.py), which makes the API a CSRF
    target: a malicious page can make the browser send a request WITH the
    cookie attached automatically. What it cannot do is attach a custom
    header — plain HTML forms and no-cors cross-site fetches can't set one.
    So every state-changing request must carry this header, proving it came
    from code that deliberately chose to call our API (our own frontend),
    not from a browser silently following a link or auto-submitting a form.

    This is a second, independent layer on top of SameSite=Lax — neither
    one alone is airtight against every browser/proxy edge case.
    """
    if request.method in STATE_CHANGING_METHODS and request.url.path.startswith("/api/"):
        if not request.headers.get(CSRF_HEADER):
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "missing_client_header",
                        "message": "This request is missing a required client header.",
                        "request_id": getattr(request.state, "request_id", None),
                    }
                },
            )

    return await call_next(request)


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Stamps every request with a unique ID, echoed back as a header.

    This is what makes "why did this request fail" answerable later: the
    request_id shows up in the error JSON returned to the client AND in
    every log line the backend emits while handling it, so a user-reported
    bug can be traced through logs without guessing which request it was.
    """
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
