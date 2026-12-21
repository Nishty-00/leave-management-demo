"""Shared fixtures.

Reference calendar (2027): Jan 1 is a Friday holiday, Jan 4 is a Monday,
Feb 1 and Mar 1 are Mondays, and Mar 15 (Monday) is a holiday.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from types import SimpleNamespace

import pytest

from leave.calendar import WorkCalendar
from leave.employees import register_employee
from leave.models import LeaveRequest, LeaveType
from leave.requests import submit_request
from leave.store import LeaveStore

TODAY = date(2027, 1, 4)


@pytest.fixture
def today() -> date:
    return TODAY


@pytest.fixture
def store() -> LeaveStore:
    return LeaveStore()


@pytest.fixture
def calendar() -> WorkCalendar:
    return WorkCalendar(
        {
            date(2027, 1, 1): "New Year's Day",
            date(2027, 3, 15): "Founders' Day",
        }
    )


@pytest.fixture
def staff(store: LeaveStore) -> SimpleNamespace:
    """Two teams: Alice manages Bob and Carol (platform); Erin manages Dave (mobile)."""
    alice = register_employee(store, "Alice Moreno", "alice@example.com", "platform")
    bob = register_employee(store, "Bob Singh", "bob@example.com", "platform", alice.id)
    carol = register_employee(
        store, "Carol Chen", "carol@example.com", "platform", alice.id
    )
    erin = register_employee(store, "Erin Novak", "erin@example.com", "mobile")
    dave = register_employee(store, "Dave Okafor", "dave@example.com", "mobile", erin.id)
    return SimpleNamespace(alice=alice, bob=bob, carol=carol, erin=erin, dave=dave)


@pytest.fixture
def submit(
    store: LeaveStore, calendar: WorkCalendar
) -> Callable[..., LeaveRequest]:
    """Submit a request with the shared store, calendar and reference date."""

    def _submit(
        employee_id: int,
        start: date,
        end: date,
        leave_type: LeaveType = LeaveType.ANNUAL,
        reason: str = "",
        today: date = TODAY,
    ) -> LeaveRequest:
        return submit_request(
            store, calendar, employee_id, leave_type, start, end, reason, today=today
        )

    return _submit
