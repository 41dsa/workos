from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.organization.entities import Department, Organization
from infrastructure.db.models.organization import DepartmentModel, OrganizationModel


def _to_org(model: OrganizationModel) -> Organization:
    return Organization(
        id=model.id,
        name=model.name,
        code=model.code,
        parent_id=model.parent_id,
        status=model.status,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_department(model: DepartmentModel) -> Department:
    return Department(
        id=model.id,
        organization_id=model.organization_id,
        name=model.name,
        code=model.code,
        parent_id=model.parent_id,
        status=model.status,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class OrganizationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_organizations(self) -> list[Organization]:
        statement = select(OrganizationModel).order_by(OrganizationModel.created_at.asc())
        return [_to_org(model) for model in self._session.scalars(statement).all()]

    def get_organization(self, organization_id: UUID) -> Organization | None:
        model = self._session.get(OrganizationModel, organization_id)
        return _to_org(model) if model else None

    def list_departments(self, organization_id: UUID | None = None) -> list[Department]:
        statement = select(DepartmentModel).order_by(DepartmentModel.code.asc())
        if organization_id is not None:
            statement = statement.where(DepartmentModel.organization_id == organization_id)
        return [_to_department(model) for model in self._session.scalars(statement).all()]
