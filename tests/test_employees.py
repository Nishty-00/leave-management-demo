import pytest

from leave.employees import deactivate_employee, register_employee
from leave.errors import EmployeeNotFoundError, InvalidRequestError
from leave.store import LeaveStore


def test_register_assigns_sequential_ids_and_defaults(store: LeaveStore) -> None:
    first = register_employee(store, "Alice", "alice@example.com", "platform")
    second = register_employee(store, "Bob", "Bob@Example.com ", "platform", first.id)

    assert (first.id, second.id) == (1, 2)
    assert second.email == "bob@example.com"
    assert second.manager_id == first.id
    assert second.annual_entitlement == 20
    assert second.active


@pytest.mark.parametrize(
    ("name", "email", "team", "entitlement"),
    [
        ("", "a@example.com", "platform", 20),
        ("Alice", "not-an-email", "platform", 20),
        ("Alice", "a@example.com", "  ", 20),
        ("Alice", "a@example.com", "platform", -1),
    ],
)
def test_register_rejects_invalid_fields(
    store: LeaveStore, name: str, email: str, team: str, entitlement: int
) -> None:
    with pytest.raises(InvalidRequestError):
        register_employee(store, name, email, team, annual_entitlement=entitlement)


def test_register_rejects_duplicate_email(store: LeaveStore) -> None:
    register_employee(store, "Alice", "alice@example.com", "platform")
    with pytest.raises(InvalidRequestError, match="already registered"):
        register_employee(store, "Alice Two", "ALICE@example.com", "mobile")


def test_register_requires_existing_manager(store: LeaveStore) -> None:
    with pytest.raises(EmployeeNotFoundError):
        register_employee(store, "Bob", "bob@example.com", "platform", manager_id=99)


def test_register_rejects_inactive_manager(store: LeaveStore) -> None:
    manager = register_employee(store, "Alice", "alice@example.com", "platform")
    deactivate_employee(store, manager.id)
    with pytest.raises(InvalidRequestError, match="not active"):
        register_employee(store, "Bob", "bob@example.com", "platform", manager.id)


def test_deactivate_employee(store: LeaveStore) -> None:
    employee = register_employee(store, "Alice", "alice@example.com", "platform")
    deactivate_employee(store, employee.id)

    assert not store.get_employee(employee.id).active
    assert store.list_employees(active_only=True) == []
    with pytest.raises(InvalidRequestError):
        deactivate_employee(store, employee.id)


def test_store_lookups(store: LeaveStore, staff) -> None:
    assert [e.name for e in store.team_members("platform")] == [
        "Alice Moreno",
        "Bob Singh",
        "Carol Chen",
    ]
    assert [e.id for e in store.direct_reports(staff.alice.id)] == [
        staff.bob.id,
        staff.carol.id,
    ]
    with pytest.raises(EmployeeNotFoundError):
        store.get_employee(42)
