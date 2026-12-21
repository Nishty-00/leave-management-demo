from datetime import date, datetime

import pytest

from leave.employees import deactivate_employee
from leave.errors import (
    EmployeeNotFoundError,
    InsufficientBalanceError,
    InvalidRequestError,
    PermissionDeniedError,
    RequestNotFoundError,
)
from leave.models import LeaveType, RequestStatus
from leave.requests import approve_request, cancel_request, reject_request
from leave.store import LeaveStore

# ---------------------------------------------------------------- submit


def test_submit_creates_pending_request(store: LeaveStore, staff, submit) -> None:
    request = submit(
        staff.bob.id, date(2027, 3, 15), date(2027, 3, 19), reason="  Family trip "
    )

    assert request.id == 1
    assert request.status is RequestStatus.PENDING
    assert request.working_days == 4  # Monday 15 March is a holiday
    assert request.reason == "Family trip"
    assert store.requests_for_employee(staff.bob.id) == [request]


def test_submit_single_day_request(staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 3), date(2027, 2, 3), LeaveType.SICK)
    assert request.working_days == 1


def test_submit_rejects_end_before_start(staff, submit) -> None:
    with pytest.raises(InvalidRequestError, match="before start"):
        submit(staff.bob.id, date(2027, 2, 5), date(2027, 2, 1))


def test_submit_rejects_start_in_the_past(staff, submit) -> None:
    with pytest.raises(InvalidRequestError, match="past"):
        submit(staff.bob.id, date(2027, 1, 1), date(2027, 1, 5))


def test_submit_allows_start_today(staff, submit, today) -> None:
    assert submit(staff.bob.id, today, today).working_days == 1


def test_submit_rejects_period_without_working_days(staff, submit) -> None:
    with pytest.raises(InvalidRequestError, match="no working days"):
        submit(staff.bob.id, date(2027, 3, 13), date(2027, 3, 15))  # Sat-Mon holiday


def test_submit_rejects_unknown_employee(staff, submit) -> None:
    with pytest.raises(EmployeeNotFoundError):
        submit(999, date(2027, 2, 1), date(2027, 2, 1))


def test_inactive_employee_cannot_submit(store: LeaveStore, staff, submit) -> None:
    deactivate_employee(store, staff.bob.id)
    with pytest.raises(InvalidRequestError, match="not active"):
        submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 1))


def test_annual_leave_requires_sufficient_balance(staff, submit) -> None:
    submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 26))  # 20 days
    with pytest.raises(InsufficientBalanceError):
        submit(staff.bob.id, date(2027, 4, 1), date(2027, 4, 1))


def test_sick_and_unpaid_leave_ignore_balance(staff, submit) -> None:
    submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 26))  # uses all 20 days
    sick = submit(staff.bob.id, date(2027, 4, 1), date(2027, 4, 2), LeaveType.SICK)
    unpaid = submit(staff.bob.id, date(2027, 4, 5), date(2027, 4, 5), LeaveType.UNPAID)
    assert (sick.working_days, unpaid.working_days) == (2, 1)


# ------------------------------------------------------- approve / reject


def test_manager_can_approve(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    decided_at = datetime(2027, 1, 5, 9, 30)

    approve_request(store, request.id, staff.alice.id, " Enjoy ", now=decided_at)

    assert request.status is RequestStatus.APPROVED
    assert request.decided_by == staff.alice.id
    assert request.decided_at == decided_at
    assert request.decision_note == "Enjoy"


def test_manager_can_reject(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    reject_request(store, request.id, staff.alice.id, "Release week")
    assert request.status is RequestStatus.REJECTED
    assert request.decision_note == "Release week"


@pytest.mark.parametrize("approver", ["carol", "erin", "bob"])
def test_only_the_direct_manager_can_decide(
    store: LeaveStore, staff, submit, approver: str
) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    with pytest.raises(PermissionDeniedError):
        approve_request(store, request.id, getattr(staff, approver).id)
    with pytest.raises(PermissionDeniedError):
        reject_request(store, request.id, getattr(staff, approver).id)
    assert request.status is RequestStatus.PENDING


def test_request_without_manager_cannot_be_decided(
    store: LeaveStore, staff, submit
) -> None:
    request = submit(staff.alice.id, date(2027, 2, 1), date(2027, 2, 2))
    with pytest.raises(PermissionDeniedError):
        approve_request(store, request.id, staff.alice.id)


def test_only_pending_requests_can_be_decided(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    approve_request(store, request.id, staff.alice.id)
    with pytest.raises(InvalidRequestError, match="only pending"):
        reject_request(store, request.id, staff.alice.id)
    with pytest.raises(InvalidRequestError):
        approve_request(store, request.id, staff.alice.id)


def test_deciding_unknown_request_raises(store: LeaveStore, staff) -> None:
    with pytest.raises(RequestNotFoundError):
        approve_request(store, 404, staff.alice.id)


# ----------------------------------------------------------------- cancel


@pytest.mark.parametrize("approve_first", [False, True])
def test_employee_can_cancel_pending_or_approved(
    store: LeaveStore, staff, submit, today, approve_first: bool
) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    if approve_first:
        approve_request(store, request.id, staff.alice.id)
    cancel_request(store, request.id, staff.bob.id, today=today)
    assert request.status is RequestStatus.CANCELLED


def test_only_the_owner_can_cancel(store: LeaveStore, staff, submit, today) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    with pytest.raises(PermissionDeniedError):
        cancel_request(store, request.id, staff.alice.id, today=today)


def test_closed_requests_cannot_be_cancelled(
    store: LeaveStore, staff, submit, today
) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    reject_request(store, request.id, staff.alice.id)
    with pytest.raises(InvalidRequestError, match="rejected"):
        cancel_request(store, request.id, staff.bob.id, today=today)


def test_cancel_allowed_on_start_date_but_not_after(
    store: LeaveStore, staff, submit
) -> None:
    first = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    second = submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 9))

    cancel_request(store, first.id, staff.bob.id, today=date(2027, 2, 1))
    with pytest.raises(InvalidRequestError, match="cannot be cancelled"):
        cancel_request(store, second.id, staff.bob.id, today=date(2027, 2, 9))

    assert first.status is RequestStatus.CANCELLED
    assert second.status is RequestStatus.PENDING
