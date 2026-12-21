"""In-memory persistence for employees and leave requests."""

from __future__ import annotations

from collections.abc import Iterable

from leave.errors import EmployeeNotFoundError, RequestNotFoundError
from leave.models import Employee, LeaveRequest, RequestStatus


class LeaveStore:
    """Keeps employees and leave requests in memory.

    Ids are allocated sequentially starting from 1, separately for
    employees and requests.
    """

    def __init__(self) -> None:
        self._employees: dict[int, Employee] = {}
        self._requests: dict[int, LeaveRequest] = {}
        self._next_employee_id = 1
        self._next_request_id = 1

    # ------------------------------------------------------------------ ids

    def next_employee_id(self) -> int:
        """Reserve and return the next free employee id."""
        employee_id = self._next_employee_id
        self._next_employee_id += 1
        return employee_id

    def next_request_id(self) -> int:
        """Reserve and return the next free request id."""
        request_id = self._next_request_id
        self._next_request_id += 1
        return request_id

    # ------------------------------------------------------------ employees

    def add_employee(self, employee: Employee) -> Employee:
        """Store ``employee`` and return it."""
        self._employees[employee.id] = employee
        return employee

    def get_employee(self, employee_id: int) -> Employee:
        """Return the employee with ``employee_id``.

        Raises:
            EmployeeNotFoundError: If no such employee exists.
        """
        try:
            return self._employees[employee_id]
        except KeyError:
            raise EmployeeNotFoundError(employee_id) from None

    def list_employees(self, active_only: bool = False) -> list[Employee]:
        """Return all employees ordered by id."""
        employees = sorted(self._employees.values(), key=lambda e: e.id)
        if active_only:
            return [e for e in employees if e.active]
        return employees

    def team_members(self, team: str, active_only: bool = True) -> list[Employee]:
        """Return the employees belonging to ``team`` ordered by id."""
        return [e for e in self.list_employees(active_only) if e.team == team]

    def direct_reports(self, manager_id: int) -> list[Employee]:
        """Return the active employees whose manager is ``manager_id``."""
        return [
            e for e in self.list_employees(active_only=True) if e.manager_id == manager_id
        ]

    # ------------------------------------------------------------- requests

    def add_request(self, request: LeaveRequest) -> LeaveRequest:
        """Store ``request`` and return it."""
        self._requests[request.id] = request
        return request

    def get_request(self, request_id: int) -> LeaveRequest:
        """Return the leave request with ``request_id``.

        Raises:
            RequestNotFoundError: If no such request exists.
        """
        try:
            return self._requests[request_id]
        except KeyError:
            raise RequestNotFoundError(request_id) from None

    def list_requests(
        self, statuses: Iterable[RequestStatus] | None = None
    ) -> list[LeaveRequest]:
        """Return all requests ordered by id, optionally filtered by status."""
        requests = sorted(self._requests.values(), key=lambda r: r.id)
        if statuses is None:
            return requests
        wanted = set(statuses)
        return [r for r in requests if r.status in wanted]

    def requests_for_employee(
        self, employee_id: int, statuses: Iterable[RequestStatus] | None = None
    ) -> list[LeaveRequest]:
        """Return the requests made by ``employee_id`` ordered by id."""
        return [r for r in self.list_requests(statuses) if r.employee_id == employee_id]
