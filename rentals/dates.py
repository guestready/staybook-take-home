from datetime import date


def month_start(day: date) -> date:
    return day.replace(day=1)


def next_month(day: date) -> date:
    start = month_start(day)
    return start.replace(year=start.year + 1, month=1) if start.month == 12 else start.replace(month=start.month + 1)


def previous_month(day: date) -> date:
    start = month_start(day)
    return start.replace(year=start.year - 1, month=12) if start.month == 1 else start.replace(month=start.month - 1)
