from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.financial import GrossProfitGroupBy, GrossProfitReport
from app.services.financial import gross_profit_report

router = APIRouter(prefix="/financial-reports", tags=["Financial reports"])


@router.get("/gross-profit", response_model=GrossProfitReport)
def get_gross_profit_report(
    db: DbSession,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    group_by: GrossProfitGroupBy = Query(default=GrossProfitGroupBy.DAY),
) -> GrossProfitReport:
    return gross_profit_report(db, start_date, end_date, group_by)
