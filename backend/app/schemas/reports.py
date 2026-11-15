from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ReportPreset(StrEnum):
    TODAY = "today"
    THIS_WEEK = "this_week"
    THIS_MONTH = "this_month"
    CUSTOM = "custom"


class ReportName(StrEnum):
    SALES = "sales"
    PURCHASES = "purchases"
    INVENTORY = "inventory"
    STOCK_MOVEMENTS = "stock-movements"
    WOMEN_INVENTORY = "women-inventory"
    MEN_INVENTORY = "men-inventory"
    CUSTOMERS = "customers"
    SUPPLIERS = "suppliers"
    INVOICES = "invoices"
    PAYMENTS = "payments"


class ReportRange(BaseModel):
    preset: ReportPreset
    start_date: date
    end_date: date


class ReportSummary(BaseModel):
    sales_count: int = 0
    sales_revenue: str = "0.00"
    purchases_count: int = 0
    purchases_total: str = "0.00"
    payments_count: int = 0
    payments_total: str = "0.00"
    invoice_count: int = 0
    outstanding_invoices: int = 0
    customers_count: int = 0
    suppliers_count: int = 0
    inventory_variants: int = 0
    inventory_units: int = 0
    low_stock_variants: int = 0
    out_of_stock_variants: int = 0
    cogs: str = "0.00"
    gross_profit: str = "0.00"
    gross_margin_percent: str = "0.00"


class ReportTrend(BaseModel):
    period: str
    sales_revenue: str = "0.00"
    cogs: str = "0.00"
    gross_profit: str = "0.00"
    purchases_total: str = "0.00"
    payments_total: str = "0.00"


class DepartmentInventorySummary(BaseModel):
    department: str
    variants: int
    units: int
    low_stock_variants: int
    out_of_stock_variants: int


class ReportsOverview(BaseModel):
    date_range: ReportRange
    summary: ReportSummary
    trends: list[ReportTrend]
    inventory_by_department: list[DepartmentInventorySummary]


class ReportPage(BaseModel):
    report: ReportName
    date_range: ReportRange
    items: list[dict[str, Any]]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
