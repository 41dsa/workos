"""Rebuild task traces and seed baseline audit entries for Stage 10."""

from __future__ import annotations

from sqlalchemy import select

from infrastructure.db.models.task import TaskModel
from infrastructure.db.session import SessionLocal
from scripts import seed_identity as identity_seed
from services.audit_service.service import AuditService
from services.observability_service.service import ObservabilityService


def seed() -> None:
    session = SessionLocal()
    try:
        obs = ObservabilityService(session)
        audit = AuditService(session)
        tasks = list(session.scalars(select(TaskModel).order_by(TaskModel.created_at.asc()).limit(25)).all())
        rebuilt = 0
        for task in tasks:
            obs.rebuild_from_task(task.id)
            rebuilt += 1

        if not audit.list_logs(action="system.bootstrap", limit=1):
            audit.write(
                actor_type="system",
                action="system.bootstrap",
                resource_type="platform",
                metadata={"stage": "stage10", "message": "observability seed"},
            )
        audit.write(
            actor_type="user",
            actor_id=identity_seed.USERS[0]["id"],
            action="observability.seed",
            resource_type="trace",
            after_data={"rebuilt_traces": rebuilt},
        )
        session.commit()
        metrics = obs.metrics()
        print("Observability seed completed.")
        print(f"rebuilt_traces={rebuilt} total_tokens={metrics.total_tokens} total_cost={metrics.total_cost}")
        print(f"audit_logs={len(audit.list_logs(limit=20))}")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
