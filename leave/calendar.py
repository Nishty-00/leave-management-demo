"""Working-day calculations that account for weekends and public holidays."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, timedelta

DEFAULT_WEEKEND: frozenset[int] = frozenset({5, 6})
"""Saturday and Sunday, as returned by :meth:`datetime.date.weekday`."""


class WorkCalendar:
    """Determines which days count as working days.

    Args:
        holidays: Public holidays, either as an iterable of dates or a mapping
            of date to holiday name.
        weekend_days: Weekday numbers (Monday=0) that are never worked.
    """

    def __init__(
        self,
        holidays: Mapping[date, str] | Iterable[date] = (),
        weekend_days: Iterable[int] = DEFAULT_WEEKEND,
    ) -> None:
        self._weekend_days = frozenset(weekend_days)
        self._holidays: dict[date, str] = {}
        if isinstance(holidays, Mapping):
            for day, name in holidays.items():
                self.add_holiday(day, name)
        else:
            for day in holidays:
                self.add_holiday(day)

    def add_holiday(self, day: date, name: str = "Public holiday") -> None:
        """Register ``day`` as a public holiday."""
        self._holidays[day] = name

    def is_holiday(self, day: date) -> bool:
        """Return ``True`` if ``day`` is a registered public holiday."""
        return day in self._holidays

    def holiday_name(self, day: date) -> str | None:
        """Return the name of the holiday on ``day``, if any."""
        return self._holidays.get(day)

    def is_weekend(self, day: date) -> bool:
        """Return ``True`` if ``day`` falls on a weekend."""
        return day.weekday() in self._weekend_days

    def is_working_day(self, day: date) -> bool:
        """Return ``True`` if ``day`` is neither a weekend nor a holiday."""
        return not self.is_weekend(day) and not self.is_holiday(day)

    def working_days_between(self, start: date, end: date) -> int:
        """Count working days from ``start`` to ``end``, both inclusive.

        Returns 0 when ``end`` is before ``start``.
        """
        count = 0
        day = start
        while day <= end:
            if self.is_working_day(day):
                count += 1
            day += timedelta(days=1)
        return count

    def next_working_day(self, day: date) -> date:
        """Return the first working day strictly after ``day``."""
        candidate = day + timedelta(days=1)
        while not self.is_working_day(candidate):
            candidate += timedelta(days=1)
        return candidate

    def holidays_between(self, start: date, end: date) -> list[tuple[date, str]]:
        """Return ``(date, name)`` pairs for holidays in ``[start, end]``, sorted."""
        return sorted(
            (day, name) for day, name in self._holidays.items() if start <= day <= end
        )
