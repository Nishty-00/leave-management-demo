from datetime import date

import pytest

from leave.employees import deactivate_employee
from leave.models import LeaveType
from leave.reports import overlapping_absences
from leave.requests import approve_request, reject_request
from leave.store import LeaveStore

WINDOW = (date(2027, 2, 8), date(2027, 2, 12))


def test_lists_teammates_with_approved_leave_in_window(
    store: LeaveStore, staff, submit
) -> None:
    carol = submit(staff.carol.id, date(2027, 2, 10), date(2027, 2, 16))
    bob = submit(staff.bob.id, date(2027, 2, 4), date(2027, 2, 9), LeaveType.SICK)
    approve_request(store, carol.id, staff.alice.id)
    approve_request(store, bob.id, staff.alice.id)

    absences = overlapping_absences(store, "platform", *WINDOW)

    assert [(a.employee.name, a.request.id) for a in absences] == [
        ("Bob Singh", bob.id),
        ("Carol Chen", carol.id),
    ]
    assert (absences[0].overlap_start, absences[0].overlap_end) == (
        date(2027, 2, 8),
        date(2027, 2, 9),
    )
    assert (absences[1].overlap_start, absences[1].overlap_end) == (
        date(2027, 2, 10),
        date(2027, 2, 12),
    )


def test_ignores_unapproved_leave_and_other_teams(
    store: LeaveStore, staff, submit
) -> None:
    submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 9))  # pending
    rejected = submit(staff.carol.id, date(2027, 2, 8), date(2027, 2, 9))
    reject_request(store, rejected.id, staff.alice.id)
    other_team = submit(staff.dave.id, date(2027, 2, 8), date(2027, 2, 9))
    approve_request(store, other_team.id, staff.erin.id)

    assert overlapping_absences(store, "platform", *WINDOW) == []
    assert [a.employee for a in overlapping_absences(store, "mobile", *WINDOW)] == [
        staff.dave
    ]


def test_leave_touching_window_edges_is_included_but_adjacent_is_not(
    store: LeaveStore, staff, submit
) -> None:
    ends_on_first_day = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 8))
    ends_day_before = submit(staff.carol.id, date(2027, 2, 1), date(2027, 2, 7))
    starts_day_after = submit(staff.carol.id, date(2027, 2, 13), date(2027, 2, 17))
    for request in (ends_on_first_day, ends_day_before, starts_day_after):
        approve_request(store, request.id, staff.alice.id)

    absences = overlapping_absences(store, "platform", *WINDOW)

    assert [a.request.id for a in absences] == [ends_on_first_day.id]


def test_inactive_teammates_are_excluded(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 8), date(2027, 2, 9))
    approve_request(store, request.id, staff.alice.id)
    deactivate_employee(store, staff.bob.id)

    assert overlapping_absences(store, "platform", *WINDOW) == []


def test_rejects_reversed_window(store: LeaveStore, staff) -> None:
    with pytest.raises(ValueError):
        overlapping_absences(store, "platform", WINDOW[1], WINDOW[0])
