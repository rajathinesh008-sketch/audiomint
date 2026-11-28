"""Pydantic request models used at the API boundary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .security import password_problems, valid_email, valid_username


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=40)

    @field_validator("username")
    @classmethod
    def _username(cls, value: str) -> str:
        value = value.strip()
        if not valid_username(value):
            raise ValueError("Username must be 3-32 characters using letters, digits, dot, dash, or underscore.")
        return value

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        value = value.strip().lower()
        if not valid_email(value):
            raise ValueError("Enter a valid email address.")
        return value

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        problems = password_problems(value)
        if problems:
            raise ValueError(" ".join(problems))
        return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().lower()
        if not valid_email(value):
            raise ValueError("Enter a valid email address.")
        return value


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _password(cls, value: str) -> str:
        problems = password_problems(value)
        if problems:
            raise ValueError(" ".join(problems))
        return value


class PasswordResetRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)


class PasswordResetVerify(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=4, max_length=12)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _password(cls, value: str) -> str:
        problems = password_problems(value)
        if problems:
            raise ValueError(" ".join(problems))
        return value


class OTPVerify(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=4, max_length=12)


class SettingsUpdate(BaseModel):
    notification_mode: Literal["simulation", "live"] | None = None
    email_enabled: bool | None = None
    sms_enabled: bool | None = None
    voice_enabled: bool | None = None
    email_recipient: str | None = Field(default=None, max_length=254)
    sms_recipient: str | None = Field(default=None, max_length=40)
    voice_recipient: str | None = Field(default=None, max_length=40)
    auto_notify_severity: Literal["INFO", "WARNING", "CRITICAL", "NEVER"] | None = None
    theme: Literal["dark", "light"] | None = None

    @field_validator("email_recipient")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return value
        value = value.strip().lower()
        if not valid_email(value):
            raise ValueError("Enter a valid email address.")
        return value


class JobCreateRequest(BaseModel):
    audio_id: int = Field(gt=0)


class NotificationRequest(BaseModel):
    channels: list[Literal["email", "sms", "voice"]] | None = None
    mode: Literal["simulation", "live"] | None = None
    category: Literal["Medical", "Police", "Fire/Rescue", "General"] | None = None
    message: str | None = Field(default=None, max_length=2000)


class TestNotificationRequest(BaseModel):
    channels: list[Literal["email", "sms", "voice"]] | None = None
    mode: Literal["simulation", "live"] | None = None
