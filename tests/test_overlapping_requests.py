from datetime import date

import pytest

from leave.errors import InvalidRequestError
from leave.models import LeaveType, RequestStatus
from leave.requests import (
    approve_request,
    cancel_request,
    find_overlapping_request,
    reject_request,
)
from leave.store import LeaveStore

# Existing booking used throughout: Mon 8 Feb - Fri 12 Feb 2027.
BOOKED_START = date(2027, 2, 8)
BOOKED_END = date(2027, 2, 12)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2027, 2, 8), date(2027, 2, 12)),  # identical
        (date(2027, 2, 4), date(2027, 2, 8)),  # ends on first booked day
        (date(2027, 2, 12), date(2027, 2, 16)),  # starts on last booked day
        (date(2027, 2, 9), date(2027, 2, 10)),  # inside
        (date(2027, 2, 1), date(2027, 2, 19)),  # encloses
    ],
)
def test_overlap_with_pending_request_is_rejected(
    store: LeaveStore, staff, submit, start: date, end: date
) -> None:
    existing = submit(staff.bob.id, BOOKED_START, BOOKED_END)

    with pytest.raises(InvalidRequestError, match="overlap"):
        submit(staff.bob.id, start, end, LeaveType.SICK)

    assert store.requests_for_employee(staff.bob.id) == [existing]


def test_overlap_with_approved_request_is_rejected(
    store: LeaveStore, staff, submit
) -> None:
    existing = submit(staff.bob.id, BOOKED_START, BOOKED_END)
    approve_request(store, existing.id, staff.alice.id)

    with pytest.raises(InvalidRequestError, match="overlap"):
        submit(staff.bob.id, date(2027, 2, 10), date(2027, 2, 10), LeaveType.UNPAID)


def test_error_names_the_conflicting_request_id(
    store: LeaveStore, staff, submit
) -> None:
    submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    conflicting = submit(staff.bob.id, BOOKED_START, BOOKED_END)
    approve_request(store, conflicting.id, staff.alice.id)

    with pytest.raises(InvalidRequestError) as excinfo:
        submit(staff.bob.id, date(2027, 2, 11), date(2027, 2, 15))

    assert conflicting.id == 2
    assert "leave request 2 " in str(excinfo.value)
    assert "approved" in str(excinfo.value)


@pytest.mark.parametrize("close", ["reject", "cancel"])
def test_rejected_or_cancelled_requests_do_not_block(
    store: LeaveStore, staff, submit, today, close: str
) -> None:
    previous = submit(staff.bob.id, BOOKED_START, BOOKED_END)
    if close == "reject":
        reject_request(store, previous.id, staff.alice.id)
    else:
        cancel_request(store, previous.id, staff.bob.id, today=today)

    replacement = submit(staff.bob.id, BOOKED_START, BOOKED_END)

    assert replacement.status is RequestStatus.PENDING
    assert replacement.id != previous.id


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2027, 2, 1), date(2027, 2, 7)),  # ends the day before
        (date(2027, 2, 13), date(2027, 2, 17)),  # starts the day after
    ],
)
def test_back_to_back_requests_are_allowed(
    staff, submit, start: date, end: date
) -> None:
    submit(staff.bob.id, BOOKED_START, BOOKED_END)
    assert submit(staff.bob.id, start, end).status is RequestStatus.PENDING


def test_other_employees_are_not_affected(staff, submit) -> None:
    submit(staff.bob.id, BOOKED_START, BOOKED_END)
    assert submit(staff.carol.id, BOOKED_START, BOOKED_END).employee_id == staff.carol.id


def test_find_overlapping_request(store: LeaveStore, staff, submit) -> None:
    existing = submit(staff.bob.id, BOOKED_START, BOOKED_END)

    weekend_after = (date(2027, 2, 13), date(2027, 2, 14))

    assert find_overlapping_request(store, staff.bob.id, BOOKED_END, BOOKED_END) is existing
    assert find_overlapping_request(store, staff.bob.id, *weekend_after) is None
    assert find_overlapping_request(store, staff.carol.id, BOOKED_START, BOOKED_END) is None
