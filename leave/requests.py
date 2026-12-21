"""Submitting leave requests and moving them through their lifecycle."""

from __future__ import annotations

from datetime import date, datetime

from leave.balances import annual_balance
from leave.calendar import WorkCalendar
from leave.errors import (
    InsufficientBalanceError,
    InvalidRequestError,
    PermissionDeniedError,
)
from leave.models import LeaveRequest, LeaveType, RequestStatus
from leave.store import LeaveStore

BLOCKING_STATUSES: tuple[RequestStatus, ...] = (
    RequestStatus.PENDING,
    RequestStatus.APPROVED,
)
"""Statuses of existing requests that new requests may not overlap."""


def submit_request(
    store: LeaveStore,
    calendar: WorkCalendar,
    employee_id: int,
    leave_type: LeaveType,
    start_date: date,
    end_date: date,
    reason: str = "",
    today: date | None = None,
) -> LeaveRequest:
    """Create a new pending leave request.

    Args:
        store: Where the request will be saved.
        calendar: Used to count the working days in the period.
        employee_id: The employee asking for leave.
        leave_type: Kind of leave being requested.
        start_date: First day of leave (inclusive).
        end_date: Last day of leave (inclusive).
        reason: Optional free-text explanation.
        today: Reference date for the "not in the past" rule. Defaults to
            :meth:`datetime.date.today`.

    Raises:
        EmployeeNotFoundError: If the employee does not exist.
        InvalidRequestError: If the employee is inactive, the dates are invalid,
            or the period overlaps one of the employee's pending or approved
            requests.
        InsufficientBalanceError: If annual leave exceeds the available balance.
    """
    employee = store.get_employee(employee_id)
    if not employee.active:
        raise InvalidRequestError(f"Employee {employee_id} is not active")

    today = today or date.today()
    if end_date < start_date:
        raise InvalidRequestError("End date must not be before start date")
    if start_date < today:
        raise InvalidRequestError("Leave cannot start in the past")

    working_days = calendar.working_days_between(start_date, end_date)
    if working_days < 1:
        raise InvalidRequestError("Requested period contains no working days")

    conflict = find_overlapping_request(store, employee_id, start_date, end_date)
    if conflict is not None:
        raise InvalidRequestError(
            f"Requested dates overlap {conflict.status} leave request {conflict.id} "
            f"({conflict.start_date.isoformat()} to {conflict.end_date.isoformat()})"
        )

    if leave_type is LeaveType.ANNUAL:
        balance = annual_balance(store, employee_id)
        if balance.available < working_days:
            raise InsufficientBalanceError(
                f"Requested {working_days} days but only "
                f"{balance.available} annual leave days are available"
            )

    request = LeaveRequest(
        id=store.next_request_id(),
        employee_id=employee_id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        working_days=working_days,
        reason=reason.strip(),
    )
    return store.add_request(request)


def find_overlapping_request(
    store: LeaveStore, employee_id: int, start_date: date, end_date: date
) -> LeaveRequest | None:
    """Return the employee's first pending or approved request sharing any day
    with ``[start_date, end_date]``, or ``None`` if the period is free.

    Rejected and cancelled requests are ignored.
    """
    for existing in store.requests_for_employee(employee_id, BLOCKING_STATUSES):
        if existing.start_date <= end_date and start_date <= existing.end_date:
            return existing
    return None


def approve_request(
    store: LeaveStore,
    request_id: int,
    manager_id: int,
    note: str = "",
    now: datetime | None = None,
) -> LeaveRequest:
    """Approve a pending request on behalf of the employee's manager.

    Raises:
        RequestNotFoundError: If the request does not exist.
        PermissionDeniedError: If ``manager_id`` is not the employee's manager.
        InvalidRequestError: If the request is not pending.
    """
    return _decide(store, request_id, manager_id, RequestStatus.APPROVED, note, now)


def reject_request(
    store: LeaveStore,
    request_id: int,
    manager_id: int,
    note: str = "",
    now: datetime | None = None,
) -> LeaveRequest:
    """Reject a pending request on behalf of the employee's manager.

    Raises:
        RequestNotFoundError: If the request does not exist.
        PermissionDeniedError: If ``manager_id`` is not the employee's manager.
        InvalidRequestError: If the request is not pending.
    """
    return _decide(store, request_id, manager_id, RequestStatus.REJECTED, note, now)


def cancel_request(
    store: LeaveStore,
    request_id: int,
    employee_id: int,
    today: date | None = None,
) -> LeaveRequest:
    """Cancel a pending or approved request on behalf of its owner.

    A request can no longer be cancelled once its start date has passed.

    Raises:
        RequestNotFoundError: If the request does not exist.
        PermissionDeniedError: If ``employee_id`` does not own the request.
        InvalidRequestError: If the request is already closed or has started.
    """
    request = store.get_request(request_id)
    if request.employee_id != employee_id:
        raise PermissionDeniedError(
            f"Employee {employee_id} cannot cancel request {request_id}"
        )
    if request.status not in (RequestStatus.PENDING, RequestStatus.APPROVED):
        raise InvalidRequestError(
            f"Request {request_id} is {request.status} and cannot be cancelled"
        )
    today = today or date.today()
    if today > request.start_date:
        raise InvalidRequestError(
            f"Request {request_id} started on {request.start_date} and cannot be cancelled"
        )
    request.status = RequestStatus.CANCELLED
    return request


def _decide(
    store: LeaveStore,
    request_id: int,
    manager_id: int,
    outcome: RequestStatus,
    note: str,
    now: datetime | None,
) -> LeaveRequest:
    request = store.get_request(request_id)
    employee = store.get_employee(request.employee_id)
    if employee.manager_id is None or employee.manager_id != manager_id:
        raise PermissionDeniedError(
            f"Employee {manager_id} is not the manager of employee {employee.id}"
        )
    if request.status is not RequestStatus.PENDING:
        raise InvalidRequestError(
            f"Request {request_id} is {request.status}; only pending requests can be decided"
        )
    request.status = outcome
    request.decided_by = manager_id
    request.decided_at = now or datetime.now()
    request.decision_note = note.strip()
    return request
