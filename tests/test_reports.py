from datetime import date

import pytest

from leave.calendar import WorkCalendar
from leave.models import LeaveType
from leave.reports import monthly_summary, on_leave
from leave.requests import approve_request, reject_request
from leave.store import LeaveStore


def test_on_leave_lists_only_approved_requests(store: LeaveStore, staff, submit) -> None:
    bob = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 5))
    carol = submit(staff.carol.id, date(2027, 2, 3), date(2027, 2, 3), LeaveType.SICK)
    dave = submit(staff.dave.id, date(2027, 2, 3), date(2027, 2, 4))
    pending = submit(staff.alice.id, date(2027, 2, 3), date(2027, 2, 3))
    approve_request(store, bob.id, staff.alice.id)
    approve_request(store, carol.id, staff.alice.id)
    reject_request(store, dave.id, staff.erin.id)

    assert on_leave(store, date(2027, 2, 3)) == [staff.bob, staff.carol]
    assert on_leave(store, date(2027, 2, 5)) == [staff.bob]
    assert on_leave(store, date(2027, 2, 8)) == []
    assert pending.status == "pending"


def test_monthly_summary_counts_working_days_per_member(
    store: LeaveStore, calendar: WorkCalendar, staff, submit
) -> None:
    bob = submit(staff.bob.id, date(2027, 3, 15), date(2027, 3, 19))  # 4 days
    carol = submit(staff.carol.id, date(2027, 3, 1), date(2027, 3, 2), LeaveType.SICK)
    approve_request(store, bob.id, staff.alice.id)
    approve_request(store, carol.id, staff.alice.id)
    submit(staff.carol.id, date(2027, 3, 22), date(2027, 3, 26))  # still pending

    summary = monthly_summary(store, calendar, "platform", 2027, 3)

    assert summary == {staff.alice.id: 0, staff.bob.id: 4, staff.carol.id: 2}


def test_monthly_summary_clips_requests_to_the_month(
    store: LeaveStore, calendar: WorkCalendar, staff, submit
) -> None:
    # Thu 25 Feb -> Wed 3 Mar: 2 working days in Feb, 3 in Mar.
    request = submit(staff.bob.id, date(2027, 2, 25), date(2027, 3, 3))
    approve_request(store, request.id, staff.alice.id)

    assert monthly_summary(store, calendar, "platform", 2027, 2)[staff.bob.id] == 2
    assert monthly_summary(store, calendar, "platform", 2027, 3)[staff.bob.id] == 3
    assert monthly_summary(store, calendar, "mobile", 2027, 3) == {
        staff.erin.id: 0,
        staff.dave.id: 0,
    }


def test_monthly_summary_handles_december_and_bad_month(
    store: LeaveStore, calendar: WorkCalendar, staff
) -> None:
    assert monthly_summary(store, calendar, "platform", 2027, 12)[staff.bob.id] == 0
    with pytest.raises(ValueError):
        monthly_summary(store, calendar, "platform", 2027, 13)
