from datetime import date

import pytest

from leave.models import LeaveType
from leave.notifications import cancelled_message, decision_message, submitted_message
from leave.requests import approve_request, cancel_request, reject_request
from leave.store import LeaveStore


def test_submitted_message_goes_to_manager(store: LeaveStore, staff, submit) -> None:
    request = submit(
        staff.bob.id, date(2027, 2, 1), date(2027, 2, 5), reason="Ski trip"
    )
    message = submitted_message(store, request)

    assert message.recipient == "alice@example.com"
    assert message.subject == f"Leave request #{request.id} from Bob Singh"
    assert "5 working day(s) of annual leave (2027-02-01 to 2027-02-05)" in message.body
    assert message.body.endswith("Reason: Ski trip")


def test_submitted_message_without_manager_goes_to_employee(
    store: LeaveStore, staff, submit
) -> None:
    request = submit(staff.alice.id, date(2027, 2, 1), date(2027, 2, 1), LeaveType.SICK)
    message = submitted_message(store, request)
    assert message.recipient == "alice@example.com"
    assert "(2027-02-01)" in message.body


def test_decision_messages(store: LeaveStore, staff, submit) -> None:
    approved = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    rejected = submit(staff.carol.id, date(2027, 2, 1), date(2027, 2, 2))
    approve_request(store, approved.id, staff.alice.id, "Have fun")
    reject_request(store, rejected.id, staff.alice.id)

    approved_msg = decision_message(store, approved)
    rejected_msg = decision_message(store, rejected)

    assert approved_msg.recipient == "bob@example.com"
    assert approved_msg.subject == f"Leave request #{approved.id} approved"
    assert approved_msg.body.endswith("was approved. Note: Have fun")
    assert rejected_msg.recipient == "carol@example.com"
    assert "Note:" not in rejected_msg.body


def test_decision_message_requires_decided_request(
    store: LeaveStore, staff, submit
) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    with pytest.raises(ValueError):
        decision_message(store, request)


def test_cancelled_message(store: LeaveStore, staff, submit, today) -> None:
    request = submit(staff.bob.id, date(2027, 2, 1), date(2027, 2, 2))
    cancel_request(store, request.id, staff.bob.id, today=today)
    message = cancelled_message(store, request)

    assert message.recipient == "alice@example.com"
    assert message.subject == f"Leave request #{request.id} cancelled"
    assert "Bob Singh cancelled their annual leave" in message.body
