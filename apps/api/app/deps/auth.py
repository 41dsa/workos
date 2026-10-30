from typing import Annotated

from fastapi import Depends, Header, Query
from sqlalchemy.orm import Session

from apps.api.app.application.identity_service import IdentityService
from apps.api.app.common.exceptions import WorkOSError
from domain.identity.entities import User
from infrastructure.db.session import get_db_session


def get_identity_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> IdentityService:
    return IdentityService(session)


def get_bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    if not authorization:
        raise WorkOSError("UNAUTHORIZED", "Missing Authorization header", status_code=401)
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise WorkOSError("UNAUTHORIZED", "Invalid Authorization header", status_code=401)
    return token


def get_sse_token(
    authorization: Annotated[str | None, Header()] = None,
    access_token: Annotated[str | None, Query()] = None,
) -> str:
    """SSE/EventSource cannot set Authorization; allow access_token query fallback."""
    if access_token:
        return access_token
    return get_bearer_token(authorization)


def get_current_user(
    token: Annotated[str, Depends(get_bearer_token)],
    identity_service: Annotated[IdentityService, Depends(get_identity_service)],
) -> User:
    return identity_service.get_current_user_from_token(token)


def get_current_user_sse(
    token: Annotated[str, Depends(get_sse_token)],
    identity_service: Annotated[IdentityService, Depends(get_identity_service)],
) -> User:
    return identity_service.get_current_user_from_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentUserSSE = Annotated[User, Depends(get_current_user_sse)]
IdentitySvc = Annotated[IdentityService, Depends(get_identity_service)]
DbSession = Annotated[Session, Depends(get_db_session)]
