"""Exception hierarchy for the leave management application."""


class LeaveError(Exception):
    """Base class for all leave management errors."""


class EmployeeNotFoundError(LeaveError):
    """Raised when an employee id does not exist in the store."""

    def __init__(self, employee_id: int) -> None:
        super().__init__(f"Employee {employee_id} not found")
        self.employee_id = employee_id


class RequestNotFoundError(LeaveError):
    """Raised when a leave request id does not exist in the store."""

    def __init__(self, request_id: int) -> None:
        super().__init__(f"Leave request {request_id} not found")
        self.request_id = request_id


class InvalidRequestError(LeaveError):
    """Raised when input data or a state transition is not valid."""


class InsufficientBalanceError(LeaveError):
    """Raised when an employee does not have enough annual leave left."""


class PermissionDeniedError(LeaveError):
    """Raised when a user attempts an action they are not allowed to perform."""
