"""Builders for notification messages.

These functions only compose messages; delivery is left to the caller.
"""

from __future__ import annotations

from dataclasses import dataclass

from leave.models import Employee, LeaveRequest, RequestStatus
from leave.store import LeaveStore


@dataclass(frozen=True)
class Notification:
    """A message ready to be delivered to a single recipient."""

    recipient: str
    subject: str
    body: str


def _period(request: LeaveRequest) -> str:
    if request.start_date == request.end_date:
        return request.start_date.isoformat()
    return f"{request.start_date.isoformat()} to {request.end_date.isoformat()}"


def _approver_for(store: LeaveStore, employee: Employee) -> Employee:
    if employee.manager_id is None:
        return employee
    return store.get_employee(employee.manager_id)


def manager_submission_message(
    request: LeaveRequest, employee: Employee, manager: Employee
) -> Notification:
    """Build the manager message for a newly submitted request."""
    period = _period(request)
    body = (
        f"{employee.name} submitted {request.leave_type} leave "
        f"for {period} ({request.working_days} working day(s)). "
        f"Request id: {request.id}."
    )
    return Notification(
        recipient=manager.email,
        subject=f"Leave request #{request.id} from {employee.name}",
        body=body,
    )


def submitted_message(store: LeaveStore, request: LeaveRequest) -> Notification:
    """Tell the employee's manager that a new request needs a decision."""
    employee = store.get_employee(request.employee_id)
    approver = _approver_for(store, employee)
    body = (
        f"{employee.name} requested {request.working_days} working day(s) of "
        f"{request.leave_type} leave ({_period(request)})."
    )
    if request.reason:
        body += f" Reason: {request.reason}"
    return Notification(
        recipient=approver.email,
        subject=f"Leave request #{request.id} from {employee.name}",
        body=body,
    )


def decision_message(store: LeaveStore, request: LeaveRequest) -> Notification:
    """Tell the employee whether their request was approved or rejected.

    Raises:
        ValueError: If the request has not been decided yet.
    """
    if request.status not in (RequestStatus.APPROVED, RequestStatus.REJECTED):
        raise ValueError(f"Request {request.id} has not been decided")
    employee = store.get_employee(request.employee_id)
    body = f"Your {request.leave_type} leave ({_period(request)}) was {request.status}."
    if request.decision_note:
        body += f" Note: {request.decision_note}"
    return Notification(
        recipient=employee.email,
        subject=f"Leave request #{request.id} {request.status}",
        body=body,
    )


def cancelled_message(store: LeaveStore, request: LeaveRequest) -> Notification:
    """Tell the employee's manager that a request was withdrawn."""
    employee = store.get_employee(request.employee_id)
    approver = _approver_for(store, employee)
    return Notification(
        recipient=approver.email,
        subject=f"Leave request #{request.id} cancelled",
        body=f"{employee.name} cancelled their {request.leave_type} leave ({_period(request)}).",
    )
