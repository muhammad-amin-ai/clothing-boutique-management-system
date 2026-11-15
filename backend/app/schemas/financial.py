from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class GrossProfitGroupBy(StrEnum):
    DAY = "day"
    MONTH = "month"


class GrossProfitPeriod(BaseModel):
    period: str
    sales_count: int = Field(ge=0)
    units_sold: int = Field(ge=0)
    sales_revenue: Decimal
    cogs: Decimal
    gross_profit: Decimal
    gross_margin_percent: Decimal


class GrossProfitReport(BaseModel):
    start_date: date | None
    end_date: date | None
    group_by: GrossProfitGroupBy
    sales_count: int = Field(ge=0)
    units_sold: int = Field(ge=0)
    sales_revenue: Decimal
    cogs: Decimal
    gross_profit: Decimal
    gross_margin_percent: Decimal
    periods: list[GrossProfitPeriod]

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        return self
