from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
NewPassword = Annotated[str, StringConstraints(min_length=12, max_length=256)]


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictSchema):
    username: Username
    password: str = Field(max_length=256)


class UserCreate(StrictSchema):
    username: Username
    display_name: DisplayName
    password: NewPassword
    email: str | None = Field(default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserUpdate(StrictSchema):
    display_name: DisplayName | None = None
    email: str | None = Field(default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    role: str | None = Field(default=None, pattern="^(admin|user)$")
    is_active: bool | None = None


class PreferencesUpdate(StrictSchema):
    preferred_language: str | None = Field(default=None, pattern="^(es|en)$")
    preferred_theme: str | None = Field(default=None, pattern="^(light|dark)$")
    current_password: str | None = Field(default=None, max_length=256)
    new_password: NewPassword | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    display_name: str
    email: str | None
    role: str
    is_active: bool
    preferred_language: str
    preferred_theme: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
