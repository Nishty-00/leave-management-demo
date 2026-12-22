"""Submit a same-day half-day leave request."""

from __future__ import annotations

from datetime import date

from leave.balances import annual_balance, has_enough_annual_leave
from leave.calendar import WorkCalendar
from leave.errors import InsufficientBalanceError, InvalidRequestError
from leave.models import LeaveRequest, LeaveType
from leave.store import LeaveStore

_HALVES = frozenset({"am", "pm"})


def submit_half_day_request(
    store: LeaveStore,
    calendar: WorkCalendar,
    employee_id: int,
    leave_type: LeaveType,
    day: date,
    half: str,
    reason: str = "",
    today: date | None = None,
) -> LeaveRequest:
    """Create a pending half-day request for one working day.

    The request covers ``day`` only. ``half`` must be ``"am"`` or ``"pm"``.
    Annual half days use the existing balance check and count as 0.5 days.
    """
    employee = store.get_employee(employee_id)
    if not employee.active:
        raise InvalidRequestError(f"Employee {employee_id} is not active")

    today = today or date.today()
    if day < today:
        raise InvalidRequestError("Leave cannot start in the past")
    if half not in _HALVES:
        raise InvalidRequestError("Half day must be 'am' or 'pm'")
    if not calendar.is_working_day(day):
        raise InvalidRequestError("Half-day leave must fall on a working day")

    if leave_type is LeaveType.ANNUAL and not has_enough_annual_leave(
        store, employee_id, 0.5
    ):
        balance = annual_balance(store, employee_id)
        raise InsufficientBalanceError(
            f"Requested 0.5 days but only "
            f"{balance.available} annual leave days are available"
        )

    request = LeaveRequest(
        id=store.next_request_id(),
        employee_id=employee_id,
        leave_type=leave_type,
        start_date=day,
        end_date=day,
        working_days=0.5,
        half_day=half,
        reason=reason.strip(),
    )
    return store.add_request(request)
