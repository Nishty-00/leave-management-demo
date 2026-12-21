from datetime import date

import pytest

from leave.errors import InvalidRequestError
from leave.models import LeaveType, RequestStatus
from leave.requests import approve_request, cancel_request, reject_request
from leave.store import LeaveStore


@pytest.mark.parametrize("approve", [False, True], ids=["pending", "approved"])
@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2027, 2, 15), date(2027, 2, 19)),
        (date(2027, 2, 10), date(2027, 2, 15)),
        (date(2027, 2, 19), date(2027, 2, 23)),
        (date(2027, 2, 17), date(2027, 2, 17)),
        (date(2027, 2, 12), date(2027, 2, 22)),
    ],
    ids=["same-dates", "overlaps-start", "overlaps-end", "within", "surrounds"],
)
def test_conflicting_dates_are_refused(
    store: LeaveStore, staff, submit, approve: bool, start: date, end: date
) -> None:
    existing = submit(staff.carol.id, date(2027, 2, 15), date(2027, 2, 19))
    if approve:
        approve_request(store, existing.id, staff.alice.id)

    with pytest.raises(InvalidRequestError, match=rf"#{existing.id}\b"):
        submit(staff.carol.id, start, end, LeaveType.UNPAID)

    assert len(store.requests_for_employee(staff.carol.id)) == 1


def test_message_identifies_the_clashing_request(store: LeaveStore, staff, submit) -> None:
    submit(staff.carol.id, date(2027, 2, 1), date(2027, 2, 3))
    submit(staff.carol.id, date(2027, 2, 8), date(2027, 2, 9))
    clashing = submit(staff.carol.id, date(2027, 3, 1), date(2027, 3, 5))

    with pytest.raises(InvalidRequestError) as excinfo:
        submit(staff.carol.id, date(2027, 3, 4), date(2027, 3, 4), LeaveType.SICK)

    assert f"#{clashing.id}" in str(excinfo.value)
    assert "#1" not in str(excinfo.value)
    assert "#2" not in str(excinfo.value)


def test_rejected_request_frees_the_dates(store: LeaveStore, staff, submit) -> None:
    first = submit(staff.carol.id, date(2027, 2, 15), date(2027, 2, 19))
    reject_request(store, first.id, staff.alice.id)

    again = submit(staff.carol.id, date(2027, 2, 15), date(2027, 2, 19))
    assert again.status is RequestStatus.PENDING


def test_cancelled_request_frees_the_dates(store: LeaveStore, staff, submit, today) -> None:
    first = submit(staff.carol.id, date(2027, 2, 15), date(2027, 2, 19))
    approve_request(store, first.id, staff.alice.id)
    cancel_request(store, first.id, staff.carol.id, today=today)

    again = submit(staff.carol.id, date(2027, 2, 16), date(2027, 2, 16))
    assert again.status is RequestStatus.PENDING


def test_adjacent_periods_are_accepted(store: LeaveStore, staff, submit) -> None:
    middle = submit(staff.carol.id, date(2027, 2, 15), date(2027, 2, 19))
    approve_request(store, middle.id, staff.alice.id)

    before = submit(staff.carol.id, date(2027, 2, 10), date(2027, 2, 14))
    after = submit(staff.carol.id, date(2027, 2, 20), date(2027, 2, 24))

    assert before.end_date == date(2027, 2, 14)
    assert after.start_date == date(2027, 2, 20)
    assert len(store.requests_for_employee(staff.carol.id)) == 3
