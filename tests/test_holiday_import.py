from datetime import date
from pathlib import Path

import pytest

from leave.calendar import WorkCalendar


def test_load_holidays_from_csv(tmp_path: Path) -> None:
    csv_file = tmp_path / "holidays.csv"
    csv_file.write_text(
        "date,name\n"
        "2027-04-02,Good Friday\n"
        "\n"
        "2027-12-25, Christmas Day \n"
        "2027-12-27\n",
        encoding="utf-8",
    )
    calendar = WorkCalendar()

    assert calendar.load_holidays_from_csv(csv_file) == 3
    assert calendar.holidays_between(date(2027, 1, 1), date(2027, 12, 31)) == [
        (date(2027, 4, 2), "Good Friday"),
        (date(2027, 12, 25), "Christmas Day"),
        (date(2027, 12, 27), "Public holiday"),
    ]
    assert not calendar.is_working_day(date(2027, 4, 2))


def test_load_holidays_from_csv_without_header_and_with_bad_date(tmp_path: Path) -> None:
    csv_file = tmp_path / "holidays.csv"
    csv_file.write_text("2027-05-03,May Day\n03/05/2027,Typo\n", encoding="utf-8")
    calendar = WorkCalendar()

    with pytest.raises(ValueError, match=":2: invalid date"):
        calendar.load_holidays_from_csv(csv_file)
    assert calendar.is_holiday(date(2027, 5, 3))
