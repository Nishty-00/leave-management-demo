from datetime import date

import pytest

from leave.balances import balance_statement, carry_forward
from leave.errors import InvalidRequestError
from leave.requests import approve_request
from leave.store import LeaveStore

TODAY = date(2027, 1, 4)


def test_carry_forward_caps_unused_days_at_five(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 5))
    approve_request(store, request.id, staff.alice.id)
    carried = carry_forward(store, staff.bob.id, 2027)
    assert carried == 5
    assert store.get_employee(staff.bob.id).annual_entitlement == 25


def test_unused_days_above_the_cap_are_forfeited(store: LeaveStore, staff) -> None:
    carried = carry_forward(store, staff.bob.id, 2027)
    assert carried == 5
    statement = balance_statement(store, staff.bob.id, 2028)
    assert statement["carried_forward"] == 5
    assert statement["entitlement"] == 20


def test_carry_forward_runs_only_once_per_year(store: LeaveStore, staff) -> None:
    carry_forward(store, staff.bob.id, 2027)
    with pytest.raises(InvalidRequestError, match="already been run"):
        carry_forward(store, staff.bob.id, 2027)


def test_balance_statement_lists_approved_annual_leave(
    store: LeaveStore, staff, submit
) -> None:
    approved = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 3))
    approve_request(store, approved.id, staff.alice.id)
    submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 9))
    statement = balance_statement(store, staff.bob.id, 2027)
    assert "pending" not in statement
    assert statement["entitlement"] == 20
    assert statement["carried_forward"] == 0
    assert statement["used"] == 3
    assert statement["available"] == 17
    assert statement["approved_requests"] == [
        {"start_date": date(2027, 2, 1), "end_date": date(2027, 2, 3), "days": 3}
    ]
