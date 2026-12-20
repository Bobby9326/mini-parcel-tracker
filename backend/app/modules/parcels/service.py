"""Business logic for parcels. Owns the transaction (commit / rollback) and coordinates
repository (DB), workflow rules and cache."""
import secrets
import string
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.pagination import Page, PageParams
from app.modules.caching.parcel_cache import ParcelCache
from app.modules.parcels.exceptions import DuplicateTrackingNumberError, ParcelNotFoundError
from app.modules.parcels.models import Parcel
from app.modules.parcels.repository import ParcelRepository
from app.modules.parcels.schemas import ParcelCreate, ParcelRead
from app.modules.workflow.enums import ParcelStatus
from app.modules.workflow.rules import INITIAL_STATUS, ensure_transition

_GENERATED_ATTEMPTS = 5
_ALPHABET = string.ascii_uppercase + string.digits


def generate_tracking_number() -> str:
    """PCL-YYYYMMDD-XXXXXX"""
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"PCL-{day}-{''.join(secrets.choice(_ALPHABET) for _ in range(6))}"


class ParcelService:
    def __init__(self, db: Session, cache: ParcelCache, repo: ParcelRepository | None = None):
        self._db = db
        self._cache = cache
        self._repo = repo or ParcelRepository(db)

    # ---- create -------------------------------------------------------------------------
    def create(self, data: ParcelCreate) -> ParcelRead:
        provided = data.tracking_number is not None
        attempts = 1 if provided else _GENERATED_ATTEMPTS
        for attempt in range(attempts):
            tracking_number = data.tracking_number or generate_tracking_number()
            parcel = Parcel(
                tracking_number=tracking_number,
                sender_name=data.sender_name,
                receiver_name=data.receiver_name,
                destination=data.destination,
                status=INITIAL_STATUS.value,  # always PENDING, never taken from the client
            )
            try:
                self._repo.add(parcel)
                self._db.commit()
            except IntegrityError:
                self._db.rollback()
                if attempt == attempts - 1:
                    raise DuplicateTrackingNumberError(tracking_number) from None
                continue  # only reachable for generated numbers: try another one
            return ParcelRead.model_validate(parcel)
        raise AssertionError("unreachable")

    # ---- read ---------------------------------------------------------------------------
    def list(self, *, status: ParcelStatus | None, params: PageParams) -> Page[ParcelRead]:
        rows, total = self._repo.list(status=status, offset=params.offset, limit=params.page_size)
        return Page.build([ParcelRead.model_validate(r) for r in rows], total, params)

    def get(self, parcel_id: int) -> ParcelRead:
        """Cache-aside: Redis first, then the database (and fill the cache)."""
        cached = self._cache.get(parcel_id)
        if cached is not None:
            return ParcelRead.model_validate(cached)

        parcel = self._repo.get(parcel_id)
        if parcel is None:
            raise ParcelNotFoundError(parcel_id)
        result = ParcelRead.model_validate(parcel)
        self._cache.set(parcel_id, result.model_dump(mode="json"))
        return result

    # ---- update status ------------------------------------------------------------------
    def update_status(self, parcel_id: int, target: ParcelStatus) -> ParcelRead:
        """Lock the row, check the workflow rule, write, commit, then drop the cache entry.

        The row lock makes "read current status -> validate -> write" atomic, so two concurrent
        requests can't both pass validation against the same old status.
        """
        try:
            parcel = self._repo.get_for_update(parcel_id)
            if parcel is None:
                raise ParcelNotFoundError(parcel_id)
            ensure_transition(ParcelStatus(parcel.status), target)
            self._repo.update_status(parcel, target)
            self._db.commit()
        except Exception:
            self._db.rollback()  # also releases the row lock
            raise

        # After commit, so nobody can re-cache the old value from a DB that's still uncommitted.
        self._cache.invalidate(parcel_id)
        return ParcelRead.model_validate(parcel)
