"""Annual leave balance calculations."""

from __future__ import annotations

from dataclasses import dataclass

from leave.models import LeaveType, RequestStatus
from leave.store import LeaveStore


@dataclass(frozen=True)
class AnnualBalance:
    """Snapshot of an employee's annual leave position.

    Attributes:
        employee_id: The employee the balance belongs to.
        entitlement: Total annual leave days granted.
        used: Working days of approved annual leave.
        pending: Working days of annual leave awaiting a decision.
    """

    employee_id: int
    entitlement: int
    used: int
    pending: int

    @property
    def available(self) -> int:
        """Days that can still be requested (pending days are reserved)."""
        return self.entitlement - self.used - self.pending


def annual_balance(store: LeaveStore, employee_id: int) -> AnnualBalance:
    """Compute the annual leave balance for ``employee_id``.

    Raises:
        EmployeeNotFoundError: If the employee does not exist.
    """
    employee = store.get_employee(employee_id)
    used = 0
    pending = 0
    for request in store.requests_for_employee(employee_id):
        if request.leave_type is not LeaveType.ANNUAL:
            continue
        if request.status is RequestStatus.APPROVED:
            used += request.working_days
        elif request.status is RequestStatus.PENDING:
            pending += request.working_days
    return AnnualBalance(
        employee_id=employee_id,
        entitlement=employee.annual_entitlement,
        used=used,
        pending=pending,
    )


def has_enough_annual_leave(store: LeaveStore, employee_id: int, days: int) -> bool:
    """Return ``True`` if ``employee_id`` can take ``days`` more annual leave."""
    return annual_balance(store, employee_id).available >= days
