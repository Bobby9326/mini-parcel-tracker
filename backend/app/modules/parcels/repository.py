"""Data access only: SQL queries and row locking. No business rules, no commit/rollback (the service owns the transaction)."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.parcels.models import Parcel
from app.modules.workflow.enums import ParcelStatus


class ParcelRepository:
    def __init__(self, db: Session):
        self._db = db

    def add(self, parcel: Parcel) -> Parcel:
        self._db.add(parcel)
        self._db.flush()  # sends the INSERT now so a duplicate tracking_number raises IntegrityError here
        return parcel

    def get(self, parcel_id: int) -> Parcel | None:
        return self._db.get(Parcel, parcel_id)

    def get_for_update(self, parcel_id: int) -> Parcel | None:
        """SELECT ... FOR UPDATE: other transactions changing this row wait until we commit/rollback."""
        stmt = select(Parcel).where(Parcel.id == parcel_id).with_for_update()
        return self._db.execute(stmt).scalar_one_or_none()

    def list(self, *, status: ParcelStatus | None, offset: int, limit: int) -> tuple[list[Parcel], int]:
        filters = [Parcel.status == status.value] if status else []
        total = self._db.execute(select(func.count()).select_from(Parcel).where(*filters)).scalar_one()
        rows = (
            self._db.execute(
                select(Parcel).where(*filters).order_by(Parcel.id.desc()).offset(offset).limit(limit)
            )
            .scalars()
            .all()
        )
        return list(rows), total

    def update_status(self, parcel: Parcel, status: ParcelStatus) -> Parcel:
        parcel.status = status.value
        self._db.flush()
        return parcel
