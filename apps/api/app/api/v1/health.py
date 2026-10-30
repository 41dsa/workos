from fastapi import APIRouter, Request

from apps.api.app.common.response import success_response
from infrastructure.config.settings import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(request: Request) -> dict:
    settings = get_settings()
    return success_response(
        {
            "status": "ok",
            "service": "api",
            "app": settings.app_name,
            "env": settings.app_env,
        },
        request_id=getattr(request.state, "request_id", ""),
    )
