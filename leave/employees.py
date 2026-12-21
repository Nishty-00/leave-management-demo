"""Employee registration and lifecycle operations."""

from __future__ import annotations

import re

from leave.errors import InvalidRequestError
from leave.models import Employee
from leave.store import LeaveStore

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def register_employee(
    store: LeaveStore,
    name: str,
    email: str,
    team: str,
    manager_id: int | None = None,
    annual_entitlement: int = 20,
) -> Employee:
    """Validate and add a new employee to ``store``.

    Raises:
        InvalidRequestError: If any field is invalid or the email is taken.
        EmployeeNotFoundError: If ``manager_id`` does not refer to an employee.
    """
    name = name.strip()
    email = email.strip().lower()
    team = team.strip()

    if not name:
        raise InvalidRequestError("Employee name must not be empty")
    if not _EMAIL_PATTERN.match(email):
        raise InvalidRequestError(f"Invalid email address: {email!r}")
    if not team:
        raise InvalidRequestError("Team must not be empty")
    if annual_entitlement < 0:
        raise InvalidRequestError("Annual entitlement must not be negative")
    if any(e.email == email for e in store.list_employees()):
        raise InvalidRequestError(f"Email {email} is already registered")
    if manager_id is not None:
        manager = store.get_employee(manager_id)
        if not manager.active:
            raise InvalidRequestError(f"Manager {manager_id} is not active")

    employee = Employee(
        id=store.next_employee_id(),
        name=name,
        email=email,
        team=team,
        manager_id=manager_id,
        annual_entitlement=annual_entitlement,
    )
    return store.add_employee(employee)


def deactivate_employee(store: LeaveStore, employee_id: int) -> Employee:
    """Mark an employee as no longer active.

    Raises:
        EmployeeNotFoundError: If the employee does not exist.
        InvalidRequestError: If the employee is already inactive.
    """
    employee = store.get_employee(employee_id)
    if not employee.active:
        raise InvalidRequestError(f"Employee {employee_id} is already inactive")
    employee.active = False
    return employee
