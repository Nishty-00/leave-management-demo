"""Small end-to-end demo: ``python -m leave``."""

from __future__ import annotations

from datetime import date

from leave.approvals import approval_queue
from leave.balances import annual_balance
from leave.calendar import WorkCalendar
from leave.employees import register_employee
from leave.models import LeaveType
from leave.notifications import decision_message, submitted_message
from leave.reports import monthly_summary, on_leave
from leave.requests import approve_request, reject_request, submit_request
from leave.store import LeaveStore


def main() -> None:
    """Run a short scenario and print what happens."""
    today = date(2027, 1, 4)
    store = LeaveStore()
    calendar = WorkCalendar({date(2027, 3, 15): "Founders' Day"})

    alice = register_employee(store, "Alice Moreno", "alice@example.com", "platform")
    bob = register_employee(store, "Bob Singh", "bob@example.com", "platform", alice.id)
    carol = register_employee(store, "Carol Chen", "carol@example.com", "platform", alice.id)

    first = submit_request(
        store, calendar, bob.id, LeaveType.ANNUAL,
        date(2027, 3, 15), date(2027, 3, 19), "Family trip", today=today,
    )
    second = submit_request(
        store, calendar, carol.id, LeaveType.SICK,
        date(2027, 3, 10), date(2027, 3, 10), today=today,
    )
    print(submitted_message(store, first).subject)
    print(submitted_message(store, second).subject)

    print("\nApproval queue for", alice.name)
    for item in approval_queue(store, alice.id):
        r = item.request
        print(f"  #{r.id} {item.employee.name}: {r.start_date}..{r.end_date} ({r.working_days}d)")

    approve_request(store, first.id, alice.id, "Enjoy!")
    reject_request(store, second.id, alice.id, "Please use self-certification")
    print("\n" + decision_message(store, first).body)
    print(decision_message(store, second).body)

    balance = annual_balance(store, bob.id)
    print(f"\n{bob.name}: {balance.available}/{balance.entitlement} annual days left")
    names = ", ".join(e.name for e in on_leave(store, date(2027, 3, 16)))
    print(f"On leave 2027-03-16: {names or 'nobody'}")
    print("March summary:", monthly_summary(store, calendar, "platform", 2027, 3))


if __name__ == "__main__":
    main()
