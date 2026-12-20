from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.workflow.enums import ParcelStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


_STATUS_LIST = ", ".join(f"'{s.value}'" for s in ParcelStatus)


class Parcel(Base):
    __tablename__ = "parcels"
    __table_args__ = (
        # Status is stored as plain text; the CHECK keeps bad values out even if someone bypasses the API.
        CheckConstraint(f"status IN ({_STATUS_LIST})", name="ck_parcels_status"),
        UniqueConstraint("tracking_number", name="uq_parcels_tracking_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tracking_number: Mapped[str] = mapped_column(String(64), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(255), nullable=False)
    receiver_name: Mapped[str] = mapped_column(String(255), nullable=False)
    destination: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ParcelStatus.PENDING.value, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
