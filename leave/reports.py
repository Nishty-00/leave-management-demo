"""Read-only reports over approved leave."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from leave.calendar import WorkCalendar
from leave.models import Employee, LeaveRequest, RequestStatus
from leave.store import LeaveStore


@dataclass(frozen=True)
class TeamAbsence:
    """Approved leave of one teammate that overlaps a planning window.

    ``overlap_start`` and ``overlap_end`` are the inclusive part of the
    leave that falls inside the window.
    """

    employee: Employee
    request: LeaveRequest
    overlap_start: date
    overlap_end: date


def on_leave(store: LeaveStore, day: date) -> list[Employee]:
    """Return employees with approved leave covering ``day``, sorted by name."""
    employee_ids = {
        r.employee_id
        for r in store.list_requests([RequestStatus.APPROVED])
        if r.covers(day)
    }
    employees = [store.get_employee(i) for i in employee_ids]
    return sorted(employees, key=lambda e: e.name)


def overlapping_absences(
    store: LeaveStore, team: str, start: date, end: date
) -> list[TeamAbsence]:
    """List approved leave of active ``team`` members overlapping ``[start, end]``.

    Intended for planning team coverage: each entry shows who is away and
    which part of the window their leave occupies. Results are ordered by
    overlap start, then employee name.

    Raises:
        ValueError: If ``end`` is before ``start``.
    """
    if end < start:
        raise ValueError("End date must not be before start date")
    members = {e.id: e for e in store.team_members(team)}
    absences = [
        TeamAbsence(
            employee=members[r.employee_id],
            request=r,
            overlap_start=max(r.start_date, start),
            overlap_end=min(r.end_date, end),
        )
        for r in store.list_requests([RequestStatus.APPROVED])
        if r.employee_id in members and r.start_date <= end and start <= r.end_date
    ]
    return sorted(absences, key=lambda a: (a.overlap_start, a.employee.name))


def monthly_summary(
    store: LeaveStore, calendar: WorkCalendar, team: str, year: int, month: int
) -> dict[int, int]:
    """Count approved working days of leave taken per team member in a month.

    Requests spanning a month boundary only contribute the days that fall
    inside the requested month. Every active team member is included, with
    zero if they took no leave.

    Returns:
        Mapping of employee id to working days of leave in the month.
    """
    if not 1 <= month <= 12:
        raise ValueError(f"Invalid month: {month}")
    month_start = date(year, month, 1)
    next_month = date(year + month // 12, month % 12 + 1, 1)
    month_end = next_month - timedelta(days=1)

    summary = {e.id: 0 for e in store.team_members(team)}
    for request in store.list_requests([RequestStatus.APPROVED]):
        if request.employee_id not in summary:
            continue
        start = max(request.start_date, month_start)
        end = min(request.end_date, month_end)
        if start <= end:
            summary[request.employee_id] += calendar.working_days_between(start, end)
    return summary
