from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic.types import StringConstraints

BusinessName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
BusinessType = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=7, max_length=32, pattern=r"^[0-9+()\-\s.]+$")
]
Address = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Timezone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
LogoUrl = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2048)]


class BusinessProfileUpdate(BaseModel):
    business_name: BusinessName
    business_type: BusinessType
    logo_url: LogoUrl | None = None
    phone: Phone | None = None
    email: EmailStr | None = None
    address: Address | None = None
    currency: str = Field(min_length=3, max_length=3)
    timezone: Timezone = "Asia/Karachi"

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("Currency must be a three-letter code.")
        return value.strip().upper()

    @field_validator("logo_url", "phone", "email", "address", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        if not value.isalpha() or not value.isupper():
            raise ValueError("Currency must be a three-letter uppercase code, such as PKR.")
        return value


class BusinessProfileRead(BusinessProfileUpdate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
