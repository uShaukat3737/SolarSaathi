from collections import defaultdict
import csv
from datetime import date, datetime
from io import StringIO
from math import fsum, isfinite

from pvmodel.expected_yield import PAKISTAN_TIME

TIME_HEADERS = {"date", "day", "datetime", "timestamp", "time", "readingdate"}
ENERGY_HEADERS = {"kwh", "energykwh", "generationkwh", "outputkwh", "yieldkwh", "productionkwh"}
DELIMITERS = (",", ";", "\t")


def parse_time(value: str) -> tuple[date, datetime | None]:
    try:
        return date.fromisoformat(value), None
    except ValueError:
        if "/" in value:
            return datetime.strptime(value, "%d/%m/%Y").date(), None
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=PAKISTAN_TIME)
    local = timestamp.astimezone(PAKISTAN_TIME)
    return local.date(), local


def find_column(fields: list[str], aliases: set[str], label: str) -> str:
    matches = [field for field in fields if "".join(c for c in field.lower() if c.isalnum()) in aliases]
    if len(matches) != 1:
        raise ValueError(f"CSV must contain exactly one {label} column.")
    return matches[0]


def parse_inverter_csv(content: str) -> dict[date, float]:
    text = content.lstrip("\ufeff\r\n")
    if not text.strip():
        raise ValueError("CSV is empty.")
    first_line = text.splitlines()[0]
    delimiter = max(DELIMITERS, key=first_line.count)
    reader = csv.DictReader(StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        timestamp_column = find_column(reader.fieldnames or [], TIME_HEADERS, "date or timestamp")
        energy_column = find_column(reader.fieldnames or [], ENERGY_HEADERS, "energy (kWh)")
        daily: dict[date, list[float]] = defaultdict(list)
        daily_totals: set[date] = set()
        seen: set[datetime] = set()
        for row in reader:
            line = reader.line_num
            if None in row or row[timestamp_column] is None or row[energy_column] is None:
                raise ValueError(f"CSV line {line} has missing or extra fields.")
            try:
                day, timestamp = parse_time(row[timestamp_column].strip())
            except ValueError as error:
                raise ValueError(f"CSV line {line} has an invalid date or timestamp.") from error
            try:
                kwh = float(row[energy_column])
            except ValueError as error:
                raise ValueError(f"CSV line {line} has invalid energy (kWh).") from error
            if not isfinite(kwh) or kwh < 0:
                raise ValueError(f"CSV line {line} requires finite, non-negative energy (kWh).")
            if timestamp is not None and timestamp in seen:
                raise ValueError(f"CSV line {line} has a duplicate timestamp.")
            if day in daily_totals or (timestamp is None and day in daily):
                raise ValueError(f"CSV line {line} repeats a daily total or mixes daily and interval energy.")
            if timestamp is None:
                daily_totals.add(day)
            else:
                seen.add(timestamp)
            daily[day].append(kwh)
        if not daily:
            raise ValueError("CSV has no readings.")
        return {day: fsum(daily[day]) for day in sorted(daily)}
    except csv.Error as error:
        raise ValueError("CSV has invalid quoting or fields.") from error
    except OverflowError as error:
        raise ValueError("CSV contains daily energy totals that are too large.") from error
