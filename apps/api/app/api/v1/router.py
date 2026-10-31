from fastapi import APIRouter

from apps.api.app.api.v1 import (
    agents,
    approvals,
    auth,
    business,
    business_objects,
    demos,
    dev_tools,
    events,
    health,
    integrations,
    knowledge,
    observability,
    organizations,
    runtimes,
    skills,
    tasks,
    tools,
    users,
    workflows,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(agents.router)
api_router.include_router(skills.router)
api_router.include_router(tools.router)
api_router.include_router(tasks.router)
api_router.include_router(approvals.router)
api_router.include_router(runtimes.router)
api_router.include_router(knowledge.router)
api_router.include_router(business.router)
api_router.include_router(business_objects.router)
api_router.include_router(integrations.router)
api_router.include_router(workflows.router)
api_router.include_router(events.router)
api_router.include_router(observability.router)
api_router.include_router(demos.router)
api_router.include_router(dev_tools.router)
