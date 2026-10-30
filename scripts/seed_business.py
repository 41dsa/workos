"""Seed integrations and sync Mock ERP/CRM/OA business objects."""

from __future__ import annotations

import uuid

from infrastructure.db.models.business import IntegrationModel
from infrastructure.db.session import SessionLocal
from scripts import seed_identity as identity_seed
from services.integration_service.service import IntegrationService

INTEGRATION_ERP_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa01")
INTEGRATION_CRM_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa02")
INTEGRATION_OA_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa03")

INTEGRATIONS = [
    {
        "id": INTEGRATION_ERP_ID,
        "name": "Mock ERP",
        "type": "erp",
        "provider": "mock-erp",
        "config": {"mode": "demo"},
    },
    {
        "id": INTEGRATION_CRM_ID,
        "name": "Mock CRM",
        "type": "crm",
        "provider": "mock-crm",
        "config": {"mode": "demo"},
    },
    {
        "id": INTEGRATION_OA_ID,
        "name": "Mock OA",
        "type": "oa",
        "provider": "mock-oa",
        "config": {"mode": "demo"},
    },
]


def seed() -> None:
    session = SessionLocal()
    try:
        for item in INTEGRATIONS:
            if session.get(IntegrationModel, item["id"]) is None:
                session.add(
                    IntegrationModel(
                        id=item["id"],
                        name=item["name"],
                        type=item["type"],
                        provider=item["provider"],
                        config=item["config"],
                        status="disconnected",
                    )
                )
        session.commit()

        service = IntegrationService(session)
        for item in INTEGRATIONS:
            service.test_connection(item["id"])
            service.sync(item["id"], organization_id=identity_seed.ORG_ID)

        from services.business_object_service.service import BusinessObjectService

        bos = BusinessObjectService(session)
        customers = bos.list_objects(object_type="customer")
        products = bos.list_objects(object_type="product")
        orders = bos.list_objects(object_type="order")
        suppliers = bos.list_objects(object_type="supplier")
        print("Business/Integration seed completed.")
        print(
            f"customers={len(customers)} products={len(products)} "
            f"orders={len(orders)} suppliers={len(suppliers)} integrations={len(INTEGRATIONS)}"
        )
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
