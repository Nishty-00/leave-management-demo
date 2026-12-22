"""Annual leave balance calculations."""

from __future__ import annotations

from dataclasses import dataclass

from leave.errors import InvalidRequestError
from leave.models import LeaveRequest, LeaveType, RequestStatus
from leave.store import LeaveStore

_CARRY_CAP = 5
_carried_forward: dict[tuple[int, int, int], int] = {}
_carry_runs: set[tuple[int, int, int]] = set()


def _store_key(store: LeaveStore) -> int:
    return id(store)


def carried_forward_days(store: LeaveStore, employee_id: int, year: int) -> int:
    """Days carried into ``year`` for ``employee_id``."""
    return _carried_forward.get((_store_key(store), employee_id, year), 0)


def _approved_annual(store: LeaveStore, employee_id: int, year: int) -> list[LeaveRequest]:
    return [
        request
        for request in store.requests_for_employee(employee_id)
        if request.leave_type is LeaveType.ANNUAL
        and request.status is RequestStatus.APPROVED
        and request.start_date.year == year
    ]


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


def carry_forward(store: LeaveStore, employee_id: int, year: int) -> int:
    """Carry up to 5 unused annual days from ``year`` into the next year.

    Days above the cap are forfeited. The carried days are added to the
    employee's entitlement. The operation can run only once per employee
    per year.

    Returns:
        The number of days carried forward.
    """
    employee = store.get_employee(employee_id)
    run_key = (_store_key(store), employee_id, year)
    if run_key in _carry_runs:
        raise InvalidRequestError(
            f"Carry forward for employee {employee_id} in {year} has already been run"
        )
    used = sum(request.working_days for request in _approved_annual(store, employee_id, year))
    unused = max(employee.annual_entitlement - used, 0)
    carried = min(unused, _CARRY_CAP)
    _carry_runs.add(run_key)
    _carried_forward[(_store_key(store), employee_id, year + 1)] = carried
    employee.annual_entitlement += carried
    return carried


def balance_statement(store: LeaveStore, employee_id: int, year: int) -> dict[str, object]:
    """Return the annual balance statement for ``year``.

    Pending days are not included. Available days are entitlement plus
    carried-forward days minus used days.
    """
    employee = store.get_employee(employee_id)
    carried = carried_forward_days(store, employee_id, year)
    entitlement = employee.annual_entitlement - carried
    approved = _approved_annual(store, employee_id, year)
    used = sum(request.working_days for request in approved)
    return {
        "entitlement": entitlement,
        "carried_forward": carried,
        "used": used,
        "approved_requests": [
            {
                "start_date": request.start_date,
                "end_date": request.end_date,
                "days": request.working_days,
            }
            for request in approved
        ],
        "available": entitlement + carried - used,
    }
