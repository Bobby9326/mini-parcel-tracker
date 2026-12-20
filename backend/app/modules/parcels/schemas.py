import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field, field_validator

from app.modules.workflow.enums import ParcelStatus
from app.modules.workflow.rules import allowed_next

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Destination = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

_TRACKING_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ParcelCreate(BaseModel):
    tracking_number: str | None = Field(
        default=None,
        description="Optional. Letters, digits, '-' and '_' (max 64). Generated when omitted.",
        examples=["TH123456789"],
    )
    sender_name: Name = Field(examples=["Somchai Jaidee"])
    receiver_name: Name = Field(examples=["สมหญิง ใจดี"])
    destination: Destination = Field(examples=["99/1 Sukhumvit Rd, Bangkok 10110"])

    @field_validator("tracking_number", mode="before")
    @classmethod
    def clean_tracking_number(cls, v):
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("must be a string")
        v = v.strip()
        if not v:
            return None  # blank means "generate one for me"
        if not _TRACKING_RE.match(v):
            raise ValueError("may only contain letters, digits, '-' and '_' (max 64 characters)")
        return v.upper()


class ParcelStatusUpdate(BaseModel):
    status: ParcelStatus


class ParcelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    sender_name: str
    receiver_name: str
    destination: str
    status: ParcelStatus
    created_at: datetime
    updated_at: datetime

    @computed_field  # lets the UI show only valid actions without duplicating the workflow rules
    @property
    def allowed_next_statuses(self) -> list[ParcelStatus]:
        return allowed_next(self.status)
