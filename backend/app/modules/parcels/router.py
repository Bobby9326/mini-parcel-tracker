from fastapi import APIRouter, Depends, Query
from fastapi import status as http_status
from redis import Redis
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.pagination import Page, PageParams
from app.core.redis import get_redis
from app.modules.caching.parcel_cache import ParcelCache
from app.modules.parcels.schemas import ParcelCreate, ParcelRead, ParcelStatusUpdate
from app.modules.parcels.service import ParcelService
from app.modules.workflow.enums import ParcelStatus

router = APIRouter(prefix="/parcels", tags=["Parcels"])

_ERRORS = {
    404: {"description": "Parcel not found"},
    409: {"description": "Duplicate tracking number or invalid status transition"},
    422: {"description": "Validation error"},
}


def get_service(db: Session = Depends(get_db), redis_client: Redis = Depends(get_redis)) -> ParcelService:
    return ParcelService(db, ParcelCache(redis_client, get_settings().cache_ttl_seconds))


@router.post(
    "",
    response_model=ParcelRead,
    status_code=http_status.HTTP_201_CREATED,
    summary="Create a parcel",
    description="Status is always PENDING. Leave tracking_number empty to have one generated.",
    responses={409: _ERRORS[409], 422: _ERRORS[422]},
)
def create_parcel(body: ParcelCreate, service: ParcelService = Depends(get_service)):
    return service.create(body)


@router.get("", response_model=Page[ParcelRead], summary="List parcels (paginated, filter by status)")
def list_parcels(
    status: ParcelStatus | None = Query(None, description="Only parcels with this status"),
    params: PageParams = Depends(),
    service: ParcelService = Depends(get_service),
):
    return service.list(status=status, params=params)


@router.get(
    "/{parcel_id}",
    response_model=ParcelRead,
    summary="Get a parcel by ID (cached in Redis)",
    responses={404: _ERRORS[404]},
)
def get_parcel(parcel_id: int, service: ParcelService = Depends(get_service)):
    return service.get(parcel_id)


@router.patch(
    "/{parcel_id}/status",
    response_model=ParcelRead,
    summary="Change a parcel's status",
    description=(
        "Allowed: PENDING -> PACKED -> SHIPPED -> DELIVERED. "
        "CANCELLED only from PENDING or PACKED. DELIVERED and CANCELLED are final."
    ),
    responses={404: _ERRORS[404], 409: _ERRORS[409], 422: _ERRORS[422]},
)
def update_parcel_status(
    parcel_id: int, body: ParcelStatusUpdate, service: ParcelService = Depends(get_service)
):
    return service.update_status(parcel_id, body.status)
