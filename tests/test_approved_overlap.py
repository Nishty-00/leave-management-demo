from datetime import date

import pytest

from leave.errors import InvalidRequestError
from leave.models import LeaveType, RequestStatus
from leave.requests import approve_request
from leave.store import LeaveStore


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2027, 2, 15), date(2027, 2, 19)),
        (date(2027, 2, 11), date(2027, 2, 15)),
        (date(2027, 2, 19), date(2027, 2, 22)),
        (date(2027, 2, 16), date(2027, 2, 17)),
    ],
)
def test_overlap_with_approved_leave_is_refused(
    store: LeaveStore, staff, submit, start: date, end: date
) -> None:
    approved = submit(staff.bob.id, date(2027, 2, 15), date(2027, 2, 19))
    approve_request(store, approved.id, staff.alice.id)

    with pytest.raises(InvalidRequestError, match="already has approved leave"):
        submit(staff.bob.id, start, end, LeaveType.SICK)

    assert store.requests_for_employee(staff.bob.id) == [approved]


def test_leave_adjacent_to_approved_leave_is_accepted(
    store: LeaveStore, staff, submit
) -> None:
    approved = submit(staff.bob.id, date(2027, 2, 15), date(2027, 2, 19))
    approve_request(store, approved.id, staff.alice.id)

    before = submit(staff.bob.id, date(2027, 2, 10), date(2027, 2, 14))
    after = submit(staff.bob.id, date(2027, 2, 20), date(2027, 2, 23))

    assert before.status is RequestStatus.PENDING
    assert after.status is RequestStatus.PENDING
