from datetime import date

from leave.balances import annual_balance, has_enough_annual_leave
from leave.models import LeaveType
from leave.requests import approve_request, cancel_request, reject_request
from leave.store import LeaveStore


def test_new_employee_has_full_entitlement(store: LeaveStore, staff) -> None:
    balance = annual_balance(store, staff.bob.id)
    assert (balance.entitlement, balance.used, balance.pending) == (20, 0, 0)
    assert balance.available == 20


def test_pending_and_approved_annual_leave_reduce_availability(
    store: LeaveStore, staff, submit
) -> None:
    approved = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 5))
    submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 9))
    approve_request(store, approved.id, staff.alice.id)

    balance = annual_balance(store, staff.bob.id)
    assert (balance.used, balance.pending, balance.available) == (5, 2, 13)


def test_rejected_cancelled_and_non_annual_leave_do_not_count(
    store: LeaveStore, staff, submit
) -> None:
    rejected = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 5))
    reject_request(store, rejected.id, staff.alice.id)
    cancelled = submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 12))
    cancel_request(store, cancelled.id, staff.bob.id, today=date(2027, 1, 4))
    submit(staff.bob.id, date(2027, 2, 15), date(2027, 2, 16), LeaveType.SICK)
    submit(staff.bob.id, date(2027, 2, 17), date(2027, 2, 17), LeaveType.UNPAID)

    assert annual_balance(store, staff.bob.id).available == 20


def test_has_enough_annual_leave(store: LeaveStore, staff, submit) -> None:
    submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 12))  # 10 days
    assert has_enough_annual_leave(store, staff.bob.id, 10)
    assert not has_enough_annual_leave(store, staff.bob.id, 11)
