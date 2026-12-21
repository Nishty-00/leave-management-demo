"""Views that help managers work through leave requests awaiting a decision."""

from __future__ import annotations

from dataclasses import dataclass

from leave.balances import AnnualBalance, annual_balance
from leave.models import Employee, LeaveRequest, RequestStatus
from leave.store import LeaveStore


@dataclass(frozen=True)
class QueueItem:
    """A pending request together with the context a manager needs to decide."""

    request: LeaveRequest
    employee: Employee
    balance: AnnualBalance


def pending_for_manager(store: LeaveStore, manager_id: int) -> list[LeaveRequest]:
    """Return pending requests from ``manager_id``'s direct reports, by id.

    Raises:
        EmployeeNotFoundError: If the manager does not exist.
    """
    store.get_employee(manager_id)
    report_ids = {e.id for e in store.direct_reports(manager_id)}
    return [
        r
        for r in store.list_requests([RequestStatus.PENDING])
        if r.employee_id in report_ids
    ]


def approval_queue(store: LeaveStore, manager_id: int) -> list[QueueItem]:
    """Return the manager's pending requests ordered by start date, then id."""
    pending = sorted(
        pending_for_manager(store, manager_id), key=lambda r: (r.start_date, r.id)
    )
    return [
        QueueItem(
            request=r,
            employee=store.get_employee(r.employee_id),
            balance=annual_balance(store, r.employee_id),
        )
        for r in pending
    ]
