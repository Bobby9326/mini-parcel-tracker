import pytest

from app.modules.workflow.enums import ParcelStatus as S
from app.modules.workflow.exceptions import InvalidTransitionError
from app.modules.workflow.rules import allowed_next, can_transition, ensure_transition, is_final


@pytest.mark.parametrize(
    "current,target",
    [(S.PENDING, S.PACKED), (S.PACKED, S.SHIPPED), (S.SHIPPED, S.DELIVERED)],
)
def test_normal_forward_flow_is_allowed(current, target):
    assert can_transition(current, target)
    ensure_transition(current, target)  # does not raise


@pytest.mark.parametrize(
    "current,target",
    [(S.PENDING, S.SHIPPED), (S.PENDING, S.DELIVERED), (S.PACKED, S.DELIVERED)],
)
def test_skipping_a_step_is_rejected(current, target):
    with pytest.raises(InvalidTransitionError):
        ensure_transition(current, target)


@pytest.mark.parametrize(
    "current,target",
    [(S.PACKED, S.PENDING), (S.SHIPPED, S.PACKED), (S.SHIPPED, S.PENDING), (S.DELIVERED, S.SHIPPED)],
)
def test_going_backwards_is_rejected(current, target):
    with pytest.raises(InvalidTransitionError):
        ensure_transition(current, target)


@pytest.mark.parametrize("current", [S.PENDING, S.PACKED])
def test_cancel_allowed_from_pending_and_packed(current):
    assert can_transition(current, S.CANCELLED)


@pytest.mark.parametrize("current", [S.SHIPPED, S.DELIVERED])
def test_cancel_rejected_once_shipped_or_delivered(current):
    with pytest.raises(InvalidTransitionError):
        ensure_transition(current, S.CANCELLED)


@pytest.mark.parametrize("final", [S.DELIVERED, S.CANCELLED])
@pytest.mark.parametrize("target", list(S))
def test_final_statuses_cannot_change_at_all(final, target):
    assert is_final(final)
    with pytest.raises(InvalidTransitionError) as exc:
        ensure_transition(final, target)
    assert "final status" in exc.value.detail


def test_same_status_is_rejected():
    with pytest.raises(InvalidTransitionError):
        ensure_transition(S.PENDING, S.PENDING)


def test_error_message_lists_allowed_next_statuses():
    with pytest.raises(InvalidTransitionError) as exc:
        ensure_transition(S.PENDING, S.SHIPPED)
    assert "PENDING" in exc.value.detail and "SHIPPED" in exc.value.detail
    assert "PACKED" in exc.value.detail
    assert exc.value.code == "INVALID_TRANSITION"
    assert exc.value.status_code == 409


def test_allowed_next_lists():
    assert allowed_next(S.PENDING) == [S.PACKED, S.CANCELLED]
    assert allowed_next(S.SHIPPED) == [S.DELIVERED]
    assert allowed_next(S.DELIVERED) == []
