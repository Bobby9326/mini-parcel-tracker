"""Service-level tests: real repository on SQLite, in-memory fake cache that records calls."""
import re

import pytest
from pydantic import ValidationError

from app.core.pagination import PageParams
from app.modules.parcels.exceptions import DuplicateTrackingNumberError, ParcelNotFoundError
from app.modules.parcels.schemas import ParcelCreate
from app.modules.parcels.service import ParcelService
from app.modules.workflow.enums import ParcelStatus as S
from app.modules.workflow.exceptions import InvalidTransitionError


class FakeCache:
    def __init__(self):
        self.store: dict[int, dict] = {}
        self.sets = 0
        self.invalidations: list[int] = []

    def get(self, parcel_id):
        return self.store.get(parcel_id)

    def set(self, parcel_id, data):
        self.sets += 1
        self.store[parcel_id] = data

    def invalidate(self, parcel_id):
        self.invalidations.append(parcel_id)
        self.store.pop(parcel_id, None)


@pytest.fixture
def cache():
    return FakeCache()


@pytest.fixture
def service(db_session, cache):
    return ParcelService(db_session, cache)


def make(tracking="TH001", **overrides):
    data = dict(tracking_number=tracking, sender_name="Somchai", receiver_name="สมหญิง", destination="Bangkok")
    data.update(overrides)
    return ParcelCreate(**data)


def test_create_always_starts_as_pending(service):
    parcel = service.create(make())
    assert parcel.status == S.PENDING
    assert parcel.id is not None


def test_create_generates_tracking_number_when_blank(service):
    parcel = service.create(make(tracking="  "))
    assert re.fullmatch(r"PCL-\d{8}-[A-Z0-9]{6}", parcel.tracking_number)


def test_duplicate_tracking_number_is_rejected(service):
    service.create(make("TH001"))
    with pytest.raises(DuplicateTrackingNumberError):
        service.create(make("th001"))  # tracking numbers are normalised to upper case


@pytest.mark.parametrize("field", ["sender_name", "receiver_name", "destination"])
def test_blank_required_fields_are_rejected(field):
    with pytest.raises(ValidationError):
        make(**{field: "   "})


def test_get_fills_cache_then_serves_from_cache(service, cache):
    created = service.create(make())
    service.get(created.id)
    service.get(created.id)
    assert cache.sets == 1  # second read came from the cache, not the DB


def test_get_unknown_parcel_raises_and_is_not_cached(service, cache):
    with pytest.raises(ParcelNotFoundError):
        service.get(999)
    assert cache.store == {}


def test_update_status_changes_status_and_invalidates_cache(service, cache):
    created = service.create(make())
    service.get(created.id)  # warm the cache
    updated = service.update_status(created.id, S.PACKED)
    assert updated.status == S.PACKED
    assert cache.invalidations == [created.id]
    assert service.get(created.id).status == S.PACKED  # no stale cached value


def test_invalid_transition_leaves_status_and_cache_untouched(service, cache):
    created = service.create(make())
    service.get(created.id)
    with pytest.raises(InvalidTransitionError):
        service.update_status(created.id, S.SHIPPED)
    assert cache.invalidations == []
    assert service.get(created.id).status == S.PENDING


def test_update_status_unknown_parcel(service):
    with pytest.raises(ParcelNotFoundError):
        service.update_status(999, S.PACKED)


def test_list_filters_by_status_and_paginates(service):
    for i in range(5):
        service.create(make(f"TH{i}"))
    first = service.list(status=None, params=PageParams(page=1, page_size=2))
    assert (first.total, first.total_pages, len(first.items)) == (5, 3, 2)
    service.update_status(first.items[0].id, S.PACKED)
    packed = service.list(status=S.PACKED, params=PageParams(page=1, page_size=10))
    assert packed.total == 1
