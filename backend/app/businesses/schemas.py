from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import ConfigDict, BaseModel, Field, field_validator

CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")


def normalize_cnic(v: str) -> str:
    v = v.strip()
    if re.fullmatch(r"\d{13}", v):
        v = f"{v[:5]}-{v[5:12]}-{v[12]}"
    if not CNIC_RE.match(v):
        raise ValueError("CNIC must be in the format 12345-1234567-1")
    return v


class BusinessProfileIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=200)
    owner_name: str | None = Field(default=None, max_length=200)
    owner_cnic: str
    registration_number: str | None = Field(default=None, max_length=64)
    sector: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    city: str | None = Field(default=None, max_length=100)
    year_established: int
    funding_sought: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    business_type: Literal["startup", "established"]
    ntn_number: str | None = Field(default=None, max_length=16, pattern=r"^$|^\d{7}-?\d?$")
    business_address: str | None = Field(default=None, max_length=300)

    @field_validator("name", "sector", "owner_name", "registration_number", "city", "description", "business_address")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("owner_cnic")
    @classmethod
    def _cnic(cls, v: str) -> str:
        return normalize_cnic(v)

    @field_validator("year_established")
    @classmethod
    def _year(cls, v: int) -> int:
        if v < 1900 or v > date.today().year:
            raise ValueError(f"year_established must be between 1900 and {date.today().year}")
        return v


class FinancialIn(BaseModel):
    revenue: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    profit_margin: Decimal | None = Field(default=None, ge=-1000, le=1000, decimal_places=2)
    growth_rate: Decimal | None = Field(default=None, ge=-100, le=100000, decimal_places=2)
    future_valuation: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    customers: int | None = Field(default=None, ge=0, le=2_147_483_647)
    prior_funding: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    monthly_expenses: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    cash_balance: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)


class FinancialCreateIn(FinancialIn):
    year: int
