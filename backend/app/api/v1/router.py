from fastapi import APIRouter

from app.api.v1.endpoints import (
    audit,
    auth,
    business_profile,
    catalog,
    customer,
    expenses,
    financial,
    health,
    inventory,
    invoices,
    pos,
    purchasing,
    reports,
    returns,
    sales,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(auth.users_router)
api_router.include_router(audit.router)
api_router.include_router(business_profile.router)
api_router.include_router(catalog.router)
api_router.include_router(inventory.router)
api_router.include_router(purchasing.router)
api_router.include_router(customer.router)
api_router.include_router(sales.router)
api_router.include_router(returns.router)
api_router.include_router(invoices.router)
api_router.include_router(expenses.router)
api_router.include_router(pos.router)
api_router.include_router(financial.router)
api_router.include_router(reports.router)
