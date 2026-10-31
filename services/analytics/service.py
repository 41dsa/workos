"""Business analytics — aggregates CS tables via Repository. No raw SQL from Agents."""

from __future__ import annotations

from sqlalchemy.orm import Session

from infrastructure.db.repositories.customer_service_repository import CustomerServiceRepository


class AnalyticsService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = CustomerServiceRepository(session)

    def order_statistics(self) -> dict:
        return self._repo.order_statistics()

    def sales_summary(self) -> dict:
        return self._repo.sales_summary()

    def ticket_statistics(self) -> dict:
        return self._repo.ticket_statistics()

    def logistics_statistics(self) -> dict:
        return self._repo.logistics_statistics()

    def customer_statistics(self) -> dict:
        return self._repo.customer_statistics()

    def overview(self) -> dict:
        return {
            "orders": self.order_statistics(),
            "sales": self.sales_summary(),
            "tickets": self.ticket_statistics(),
            "logistics": self.logistics_statistics(),
            "customers": self.customer_statistics(),
            "source": "postgresql:customers|orders|logistics|tickets",
        }
