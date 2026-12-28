from __future__ import annotations

from datetime import date

from decimal import Decimal
from typing import Literal

from pydantic import ConfigDict, BaseModel, Field, field_validator, model_validator

Stage = Literal["early", "growth", "established"]


class InvestorProfileIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    display_name: str = Field(min_length=2, max_length=200)
    organization: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=5000)
    interest_text: str | None = Field(default=None, max_length=2000)
    sectors: list[str] = Field(min_length=1, max_length=30)
    stages: list[Stage] = Field(min_length=1)
    ticket_min: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    ticket_max: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    visibility: Literal["verified_businesses", "hidden"] = "verified_businesses"

    @field_validator("sectors")
    @classmethod
    def _sectors(cls, v: list[str]) -> list[str]:
        out = []
        for s in v:
            s = s.strip()
            if not 2 <= len(s) <= 100:
                raise ValueError("each sector must be 2-100 characters")
            if s.lower() not in [o.lower() for o in out]:
                out.append(s)
        return out

    @field_validator("stages")
    @classmethod
    def _stages(cls, v):
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _ticket(self):
        if self.ticket_min > self.ticket_max:
            raise ValueError("ticket_min must not be greater than ticket_max")
        return self


class PortfolioIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company: str = Field(min_length=1, max_length=200)
    sector: str | None = Field(default=None, max_length=100)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    roi: Decimal | None = Field(default=None, ge=-100, le=100000, decimal_places=2)
    year: int | None = Field(default=None, ge=1900, le=2100)

    @field_validator("year")
    @classmethod
    def _not_future(cls, v: int | None) -> int | None:
        if v is not None and v > date.today().year:
            raise ValueError("An investment year cannot be in the future")
        return v
