from uuid import UUID

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError
from domain.organization.entities import Department, Organization
from infrastructure.db.repositories.organization_repository import OrganizationRepository


class OrganizationService:
    def __init__(self, session: Session) -> None:
        self._repo = OrganizationRepository(session)

    def list_organizations(self) -> list[Organization]:
        return self._repo.list_organizations()

    def get_organization(self, organization_id: UUID) -> Organization:
        organization = self._repo.get_organization(organization_id)
        if organization is None:
            raise NotFoundError("组织不存在")
        return organization

    def list_departments(self, organization_id: UUID | None = None) -> list[Department]:
        return self._repo.list_departments(organization_id)
