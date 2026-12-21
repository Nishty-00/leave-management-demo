from datetime import date

from leave.calendar import WorkCalendar


def test_weekdays_are_working_days(calendar: WorkCalendar) -> None:
    assert calendar.is_working_day(date(2027, 1, 4))
    assert calendar.is_working_day(date(2027, 1, 8))


def test_weekends_and_holidays_are_not_working_days(calendar: WorkCalendar) -> None:
    assert not calendar.is_working_day(date(2027, 1, 9))  # Saturday
    assert not calendar.is_working_day(date(2027, 1, 10))  # Sunday
    assert not calendar.is_working_day(date(2027, 3, 15))  # Founders' Day
    assert calendar.holiday_name(date(2027, 3, 15)) == "Founders' Day"


def test_working_days_between_is_inclusive(calendar: WorkCalendar) -> None:
    assert calendar.working_days_between(date(2027, 2, 1), date(2027, 2, 1)) == 1
    assert calendar.working_days_between(date(2027, 2, 1), date(2027, 2, 5)) == 5


def test_working_days_between_skips_weekends_and_holidays(
    calendar: WorkCalendar,
) -> None:
    # Mon 15 Mar is a holiday; 15-21 Mar contains four working days.
    assert calendar.working_days_between(date(2027, 3, 15), date(2027, 3, 21)) == 4
    # Two full weeks.
    assert calendar.working_days_between(date(2027, 2, 1), date(2027, 2, 14)) == 10


def test_working_days_between_reversed_range_is_zero(calendar: WorkCalendar) -> None:
    assert calendar.working_days_between(date(2027, 2, 5), date(2027, 2, 1)) == 0


def test_next_working_day_skips_weekend_and_holiday(calendar: WorkCalendar) -> None:
    assert calendar.next_working_day(date(2027, 2, 1)) == date(2027, 2, 2)
    # Friday 12 Mar -> weekend -> Monday 15 Mar holiday -> Tuesday 16 Mar.
    assert calendar.next_working_day(date(2027, 3, 12)) == date(2027, 3, 16)


def test_holidays_between_returns_sorted_pairs(calendar: WorkCalendar) -> None:
    assert calendar.holidays_between(date(2026, 12, 1), date(2027, 12, 31)) == [
        (date(2027, 1, 1), "New Year's Day"),
        (date(2027, 3, 15), "Founders' Day"),
    ]
    assert calendar.holidays_between(date(2027, 2, 1), date(2027, 2, 28)) == []


def test_custom_weekend_and_plain_holiday_list() -> None:
    calendar = WorkCalendar([date(2027, 2, 3)], weekend_days={4, 5})
    assert not calendar.is_working_day(date(2027, 2, 5))  # Friday
    assert calendar.is_working_day(date(2027, 2, 7))  # Sunday
    assert calendar.holiday_name(date(2027, 2, 3)) == "Public holiday"
