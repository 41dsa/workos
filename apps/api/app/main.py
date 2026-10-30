from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from apps.api.app.api.v1.router import api_router
from apps.api.app.common.exceptions import WorkOSError
from apps.api.app.common.logging import configure_logging
from apps.api.app.common.middleware import RequestIdMiddleware
from apps.api.app.common.response import error_response
from infrastructure.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(service="api", level="DEBUG" if settings.debug else "INFO")

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestIdMiddleware)

    @application.exception_handler(WorkOSError)
    async def workos_error_handler(request: Request, exc: WorkOSError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                code=exc.code,
                message=exc.message,
                request_id=request_id,
                details=exc.details,
            ),
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        return JSONResponse(
            status_code=422,
            content=error_response(
                code="VALIDATION_ERROR",
                message="Request validation failed",
                request_id=request_id,
                details={"errors": exc.errors()},
            ),
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                code="HTTP_ERROR",
                message=str(exc.detail),
                request_id=request_id,
            ),
        )

    application.include_router(api_router, prefix=settings.api_prefix)
    return application


app = create_app()
