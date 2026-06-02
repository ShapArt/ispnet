from fastapi import APIRouter

from app.api.routes import public, audit, auth, billing, contracts, customers, governance, health, noc, notifications, ops, portal, provisioning, quality, reports, risk, security, sre, tickets

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(public.router, prefix="/public", tags=["public"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(contracts.router, prefix="/contracts", tags=["contracts"])
api_router.include_router(customers.router, prefix="/customers", tags=["customers"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
api_router.include_router(noc.router, prefix="/noc", tags=["noc"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])

api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(portal.router, prefix="/portal", tags=["customer-portal"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])


api_router.include_router(security.router, prefix="/security", tags=["security"])
api_router.include_router(ops.router, prefix="/ops", tags=["operations"])
api_router.include_router(provisioning.router, prefix="/provisioning", tags=["provisioning"])

api_router.include_router(governance.router, prefix="/governance", tags=["governance"])
api_router.include_router(risk.router, prefix="/risk", tags=["risk"])
api_router.include_router(quality.router, prefix="/quality", tags=["quality"])
api_router.include_router(sre.router, prefix="/sre", tags=["sre"])
