"""Status workflow rules. This is the ONLY place that knows which status changes are allowed.

    PENDING -> PACKED -> SHIPPED -> DELIVERED
    PENDING / PACKED  -> CANCELLED
    DELIVERED / CANCELLED are final.

To add or change a rule (e.g. a new RETURNED status), edit the enum and TRANSITIONS only.
Pure functions, no DB or Redis: trivial to unit test.
"""
from app.modules.workflow.enums import ParcelStatus
from app.modules.workflow.exceptions import InvalidTransitionError

S = ParcelStatus

TRANSITIONS: dict[ParcelStatus, tuple[ParcelStatus, ...]] = {
    S.PENDING: (S.PACKED, S.CANCELLED),
    S.PACKED: (S.SHIPPED, S.CANCELLED),
    S.SHIPPED: (S.DELIVERED,),
    S.DELIVERED: (),
    S.CANCELLED: (),
}

INITIAL_STATUS = S.PENDING


def allowed_next(current: ParcelStatus) -> list[ParcelStatus]:
    return list(TRANSITIONS[current])


def is_final(status: ParcelStatus) -> bool:
    return not TRANSITIONS[status]


def can_transition(current: ParcelStatus, target: ParcelStatus) -> bool:
    return target in TRANSITIONS[current]


def ensure_transition(current: ParcelStatus, target: ParcelStatus) -> None:
    """Raise InvalidTransitionError (HTTP 409) with a helpful message if the change isn't allowed."""
    if can_transition(current, target):
        return
    if is_final(current):
        raise InvalidTransitionError(f"{current.value} is a final status and can't be changed.")
    allowed = ", ".join(s.value for s in TRANSITIONS[current])
    raise InvalidTransitionError(
        f"Can't change status from {current.value} to {target.value}. Allowed next status: {allowed}."
    )
