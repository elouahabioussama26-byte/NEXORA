from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Literal["it", "rh"]
    departement: str | None = None


class UserUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    role: Literal["it", "rh"] | None = None
    departement: str | None = None
    statut: Literal["actif", "desactive"] | None = None
