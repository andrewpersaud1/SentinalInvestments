import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.middleware import csrf_protection_middleware, request_id_middleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

settings = get_settings()

app = FastAPI(title="Sentinel API", version="0.1.0")

# Registration order matters here: Starlette wraps middleware so the LAST
# one registered runs FIRST on the way in. request_id needs to run before
# csrf_protection so a rejected request still carries a request_id in its
# error body — so request_id is registered second, making it outermost.
app.middleware("http")(csrf_protection_middleware)
app.middleware("http")(request_id_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "request_id": request_id,
            }
        },
    )


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Liveness/readiness probe for the hosting platform — no auth, no DB hit."""
    return {"status": "ok"}


app.include_router(api_router)
