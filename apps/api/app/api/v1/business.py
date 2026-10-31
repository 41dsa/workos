from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.customer_service import TicketCreateRequest, TicketReplyRequest
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.analytics.service import AnalyticsService
from services.content.service import ContentService
from services.customer_service.service import CustomerServiceService
from services.meeting.service import MeetingService

router = APIRouter(prefix="/business", tags=["business-customer-service"])


@router.get("/customers/{customer_no}")
def get_customer(
    customer_no: str,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = CustomerServiceService(session)
    data = service.get_customer(customer_no)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/orders/{order_no}")
def get_order(
    order_no: str,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = CustomerServiceService(session)
    data = service.get_order(order_no)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/logistics/{tracking_no}")
def get_logistics(
    tracking_no: str,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = CustomerServiceService(session)
    data = service.get_logistics(tracking_no)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("/tickets")
def create_ticket(
    body: TicketCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "write")
    service = CustomerServiceService(session)
    data = service.create_ticket(
        customer_no=body.customer_no,
        subject=body.subject,
        description=body.description,
        order_no=body.order_no,
        category=body.category,
        initial_message=body.initial_message,
    )
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/tickets/{ticket_no}")
def get_ticket(
    ticket_no: str,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    service = CustomerServiceService(session)
    data = service.get_ticket(ticket_no)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("/tickets/{ticket_no}/reply")
def reply_ticket(
    ticket_no: str,
    body: TicketReplyRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "write")
    service = CustomerServiceService(session)
    data = service.reply_ticket(
        ticket_no,
        content=body.content,
        sender_type=body.sender_type,
        sender_name=body.sender_name or current_user.username,
    )
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/overview")
def analytics_overview(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).overview()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/orders")
def analytics_orders(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).order_statistics()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/sales")
def analytics_sales(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).sales_summary()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/tickets")
def analytics_tickets(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).ticket_statistics()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/logistics")
def analytics_logistics(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).logistics_statistics()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/analytics/customers")
def analytics_customers(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = AnalyticsService(session).customer_statistics()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/content-drafts")
def list_content_drafts(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = ContentService(session).list_drafts()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/meeting-records")
def list_meeting_records(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "business_object", "read")
    data = MeetingService(session).list_meetings()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
