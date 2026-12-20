from app.core.exceptions import ConflictError


class InvalidTransitionError(ConflictError):
    code = "INVALID_TRANSITION"
