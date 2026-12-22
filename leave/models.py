"""Domain models for the leave management application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum


class LeaveType(StrEnum):
    """Kinds of leave an employee can request."""

    ANNUAL = "annual"
    SICK = "sick"
    UNPAID = "unpaid"


class RequestStatus(StrEnum):
    """Lifecycle states of a leave request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass
class Employee:
    """A member of staff who can request and approve leave.

    Attributes:
        id: Unique identifier assigned by the store.
        name: Display name.
        email: Contact address used for notifications.
        team: Name of the team the employee belongs to.
        manager_id: Id of the employee's manager, or ``None`` for top-level staff.
        annual_entitlement: Number of annual leave days granted per year.
        active: Whether the employee is currently employed.
    """

    id: int
    name: str
    email: str
    team: str
    manager_id: int | None = None
    annual_entitlement: int = 20
    active: bool = True


@dataclass
class LeaveRequest:
    """A request for time off.

    ``start_date`` and ``end_date`` are both inclusive. ``working_days`` is
    calculated at submission time using the configured work calendar.
    """

    id: int
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    working_days: int
    reason: str = ""
    status: RequestStatus = RequestStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    decided_by: int | None = None
    decided_at: datetime | None = None
    decision_note: str = ""
    certificate_ref: str | None = None

    def covers(self, day: date) -> bool:
        """Return ``True`` if ``day`` falls within the requested period."""
        return self.start_date <= day <= self.end_date
