from app.core.exceptions import ConflictError, NotFoundError


class ParcelNotFoundError(NotFoundError):
    code = "PARCEL_NOT_FOUND"

    def __init__(self, parcel_id: int):
        super().__init__(f"Parcel {parcel_id} not found.")


class DuplicateTrackingNumberError(ConflictError):
    code = "DUPLICATE_TRACKING_NUMBER"

    def __init__(self, tracking_number: str):
        super().__init__(f"Tracking number '{tracking_number}' already exists.")
