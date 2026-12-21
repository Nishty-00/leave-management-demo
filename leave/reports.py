"""Read-only reports over approved leave."""

from __future__ import annotations

from datetime import date, timedelta

from leave.calendar import WorkCalendar
from leave.models import Employee, RequestStatus
from leave.store import LeaveStore


def on_leave(store: LeaveStore, day: date) -> list[Employee]:
    """Return employees with approved leave covering ``day``, sorted by name."""
    employee_ids = {
        r.employee_id
        for r in store.list_requests([RequestStatus.APPROVED])
        if r.covers(day)
    }
    employees = [store.get_employee(i) for i in employee_ids]
    return sorted(employees, key=lambda e: e.name)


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
