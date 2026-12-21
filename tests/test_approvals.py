from datetime import date

import pytest

from leave.approvals import approval_queue, pending_for_manager
from leave.errors import EmployeeNotFoundError
from leave.requests import approve_request
from leave.store import LeaveStore


def test_pending_for_manager_only_includes_direct_reports(
    store: LeaveStore, staff, submit
) -> None:
    bob_request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    carol_request = submit(staff.carol.id, date(2027, 2, 3), date(2027, 2, 3))
    submit(staff.dave.id, date(2027, 2, 1), date(2027, 2, 2))
    decided = submit(staff.carol.id, date(2027, 3, 1), date(2027, 3, 1))
    approve_request(store, decided.id, staff.alice.id)

    assert pending_for_manager(store, staff.alice.id) == [bob_request, carol_request]
    assert pending_for_manager(store, staff.bob.id) == []


def test_pending_for_unknown_manager_raises(store: LeaveStore) -> None:
    with pytest.raises(EmployeeNotFoundError):
        pending_for_manager(store, 7)


def test_approval_queue_is_sorted_by_start_date(
    store: LeaveStore, staff, submit
) -> None:
    late = submit(staff.bob.id, date(2027, 4, 5), date(2027, 4, 6))
    early = submit(staff.carol.id, date(2027, 2, 1), date(2027, 2, 2))
    middle = submit(staff.bob.id, date(2027, 3, 1), date(2027, 3, 1))

    queue = approval_queue(store, staff.alice.id)

    assert [item.request.id for item in queue] == [early.id, middle.id, late.id]
    assert queue[0].employee == staff.carol
    assert queue[1].balance.pending == 3
