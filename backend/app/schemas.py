from datetime import date as Date
from decimal import Decimal
from typing import Literal
from pydantic import field_validator, BaseModel, Field, ConfigDict, EmailStr, SecretStr


class Login(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)


class Name(BaseModel):
    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, v):
        return v.strip() if isinstance(v, str) else v

    name: str = Field(min_length=1, max_length=80)


class Register(Name, Login):
    pass


class Entry(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    date: Date = Field(ge=Date(1900, 1, 1), le=Date(2200, 12, 31))
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    category: str = Field(min_length=1, max_length=60)
    merchant: str = Field(min_length=1, max_length=120)
    payment: str = Field(min_length=1, max_length=50)
    location: str | None = Field(None, max_length=100)


class Review(BaseModel):
    transaction_id: int
    verdict: Literal["Expected", "Unexpected", "Incorrect detection"]
