from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.reports import ReportName, ReportPage, ReportPreset, ReportsOverview
from app.services.reports import report_page, reports_overview, resolve_range

router = APIRouter(prefix="/reports", tags=["Reports & analytics"])


@router.get("/overview", response_model=ReportsOverview)
def get_reports_overview(
    db: DbSession,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)),
    preset: ReportPreset = Query(default=ReportPreset.THIS_MONTH),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> ReportsOverview:
    return reports_overview(db, resolve_range(preset, start_date, end_date))


@router.get("/{report_name}", response_model=ReportPage)
def get_report_page(
    report_name: ReportName,
    db: DbSession,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER)),
    preset: ReportPreset = Query(default=ReportPreset.THIS_MONTH),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ReportPage:
    date_range = resolve_range(preset, start_date, end_date)
    return report_page(db, report_name, date_range, limit, offset)
