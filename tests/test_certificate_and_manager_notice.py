from datetime import date

import pytest

from leave.errors import InvalidRequestError
from leave.models import LeaveType
from leave.notifications import manager_submission_message
from leave.requests import submit_request
from leave.store import LeaveStore

TODAY = date(2027, 1, 4)


def test_sick_leave_over_two_days_requires_certificate(
    store: LeaveStore, calendar, staff
) -> None:
    with pytest.raises(InvalidRequestError, match="certificate"):
        submit_request(
            store,
            calendar,
            staff.bob.id,
            LeaveType.SICK,
            date(2027, 2, 1),
            date(2027, 2, 3),
            today=TODAY,
        )


def test_short_sick_leave_does_not_require_certificate(
    store: LeaveStore, calendar, staff
) -> None:
    request = submit_request(
        store,
        calendar,
        staff.bob.id,
        LeaveType.SICK,
        date(2027, 2, 1),
        date(2027, 2, 2),
        today=TODAY,
    )
    assert request.working_days == 2
    assert request.certificate_ref is None


def test_certificate_reference_is_stored(store: LeaveStore, calendar, staff) -> None:
    request = submit_request(
        store,
        calendar,
        staff.bob.id,
        LeaveType.SICK,
        date(2027, 2, 1),
        date(2027, 2, 3),
        today=TODAY,
        certificate_ref=" CERT-9 ",
    )
    assert request.certificate_ref == "CERT-9"
    assert store.get_request(request.id).certificate_ref == "CERT-9"


def test_manager_message_names_request_details(store: LeaveStore, staff, submit) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 5))
    message = manager_submission_message(request, staff.bob, staff.alice)
    assert message.recipient == "alice@example.com"
    assert "Bob Singh" in message.body
    assert "annual" in message.body
    assert "2027-02-01" in message.body and "2027-02-05" in message.body
    assert "5 working day" in message.body
    assert str(request.id) in message.body
    assert request.manager_message is not None
    assert request.manager_message.body == message.body


def test_employee_without_manager_gets_no_manager_message(
    store: LeaveStore, staff, submit
) -> None:
    request = submit(staff.alice.id, date(2027, 2, 1), date(2027, 2, 1), LeaveType.SICK)
    assert request.manager_message is None
