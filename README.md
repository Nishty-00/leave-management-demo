# Leave Management Demo

A small, dependency-free employee leave management library written in plain
Python 3.11+. All data lives in memory, which makes it easy to read, test and
extend.

## Features

- Register and deactivate employees, each with a team and optional manager.
- Work calendar with weekends and configurable public holidays.
- Submit annual, sick and unpaid leave; working days are calculated
  automatically and annual leave is checked against the employee's balance.
- Managers approve or reject requests from their direct reports; employees
  can cancel their own requests until the leave starts.
- Approval queue, notification message builders, and simple reports
  (who is on leave on a given day, monthly days taken per team member).

## Layout

```
leave/
  models.py         Employee, LeaveRequest, LeaveType, RequestStatus
  errors.py         Exception hierarchy
  store.py          In-memory LeaveStore
  calendar.py       WorkCalendar (weekends + public holidays)
  employees.py      register_employee, deactivate_employee
  balances.py       annual_balance, has_enough_annual_leave
  requests.py       submit / approve / reject / cancel
  approvals.py      pending_for_manager, approval_queue
  notifications.py  Message builders
  reports.py        on_leave, monthly_summary
  __main__.py       Demo script
tests/              pytest suite
```

## Getting started

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest
```

Run the demo:

```bash
python -m leave
```

Run the tests:

```bash
pytest
```
