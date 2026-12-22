from datetime import date

import pytest

from leave.balances import annual_balance
from leave.errors import InvalidRequestError
from leave.half_day import submit_half_day_request
from leave.models import LeaveType
from leave.requests import approve_request
from leave.store import LeaveStore

TODAY = date(2027, 1, 4)


def test_half_day_request_is_morning_or_afternoon_on_one_day(
    store: LeaveStore, calendar, staff
) -> None:
    morning = submit_half_day_request(
        store, calendar, staff.bob.id, LeaveType.ANNUAL, date(2027, 2, 3), "am", today=TODAY
    )
    afternoon = submit_half_day_request(
        store, calendar, staff.bob.id, LeaveType.SICK, date(2027, 2, 4), "pm", today=TODAY
    )
    assert morning.start_date == morning.end_date == date(2027, 2, 3)
    assert morning.half_day == "am"
    assert afternoon.half_day == "pm"
    with pytest.raises(InvalidRequestError, match="am"):
        submit_half_day_request(
            store, calendar, staff.bob.id, LeaveType.ANNUAL, date(2027, 2, 5), "evening", today=TODAY
        )


def test_half_day_counts_as_half_a_working_day(store: LeaveStore, calendar, staff) -> None:
    request = submit_half_day_request(
        store, calendar, staff.bob.id, LeaveType.UNPAID, date(2027, 2, 3), "am", today=TODAY
    )
    assert request.working_days == 0.5


def test_half_day_on_non_working_day_is_rejected(store: LeaveStore, calendar, staff) -> None:
    with pytest.raises(InvalidRequestError, match="working day"):
        submit_half_day_request(
            store, calendar, staff.bob.id, LeaveType.ANNUAL, date(2027, 2, 6), "am", today=TODAY
        )
    with pytest.raises(InvalidRequestError, match="working day"):
        submit_half_day_request(
            store, calendar, staff.bob.id, LeaveType.ANNUAL, date(2027, 3, 15), "pm", today=TODAY
        )


def test_annual_half_day_reduces_balance_by_half(
    store: LeaveStore, calendar, staff
) -> None:
    request = submit_half_day_request(
        store, calendar, staff.bob.id, LeaveType.ANNUAL, date(2027, 2, 3), "pm", today=TODAY
    )
    approve_request(store, request.id, staff.alice.id)
    balance = annual_balance(store, staff.bob.id)
    assert balance.used == 0.5
    assert balance.available == 19.5
