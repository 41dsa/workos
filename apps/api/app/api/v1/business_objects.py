from uuid import UUID

from fastapi import APIRouter, Query, Request

from apps.api.app.api.v1.schemas.business import BusinessObjectOut, BusinessObjectRelationOut
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.business_object_service.service import TYPED_ENDPOINTS, BusinessObjectService

router = APIRouter(tags=["business-objects"])


def _serialize(item) -> dict:
    return BusinessObjectOut.model_validate(item, from_attributes=True).model_dump(mode="json")


@router.get("/business-objects")
def list_business_objects(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    object_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = BusinessObjectService(session)
    items = service.list_objects(object_type=object_type, q=q)
    return success_response(
        [_serialize(item) for item in items],
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/business-objects/{object_id}")
def get_business_object(
    object_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = BusinessObjectService(session)
    item = service.get_object(object_id)
    return success_response(_serialize(item), request_id=getattr(request.state, "request_id", ""))


@router.get("/business-objects/{object_id}/relations")
def list_business_object_relations(
    object_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = BusinessObjectService(session)
    relations = service.relations(object_id)
    data = [
        BusinessObjectRelationOut(
            relation_type=rel.relation_type,
            target=BusinessObjectOut.model_validate(rel.target, from_attributes=True),
        ).model_dump(mode="json")
        for rel in relations
    ]
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


def _typed_list_handler(object_type: str):
    def handler(
        request: Request,
        current_user: CurrentUser,
        identity_service: IdentitySvc,
        session: DbSession,
        q: str | None = Query(default=None),
    ) -> dict:
        identity_service.require_permission(current_user, "business_object", "read")
        service = BusinessObjectService(session)
        items = service.list_objects(object_type=object_type, q=q)
        return success_response(
            [_serialize(item) for item in items],
            request_id=getattr(request.state, "request_id", ""),
        )

    return handler


for path, object_type in TYPED_ENDPOINTS.items():
    router.add_api_route(
        f"/{path}",
        _typed_list_handler(object_type),
        methods=["GET"],
        name=f"list_{path}",
    )
