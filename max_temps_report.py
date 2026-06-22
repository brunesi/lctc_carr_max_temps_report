#!/usr/bin/env python3
"""
Report maximum temperature fields from *_journal.log files.

Output format:
id;temperature_number;temperature_value;timestamp
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


TEMP_FIELD_START = 13
TEMP_FIELD_END = 17
TIMESTAMP_FIELD = 28


@dataclass
class MaxTemp:
    value: float
    raw_value: str
    timestamp: str


def iter_journal_files(path: Path) -> list[Path]:
    if path.is_file():
        if path.name.endswith("_journal.log"):
            return [path]
        return []

    return sorted(p for p in path.glob("*_journal.log") if p.is_file())


def file_id(log_file: Path) -> str:
    return log_file.name.split("_", 1)[0]


def update_maxima_from_line(maxima: list[MaxTemp | None], line: str) -> None:
    fields = line.split()

    if len(fields) <= max(TEMP_FIELD_END, TIMESTAMP_FIELD):
        return

    timestamp = fields[TIMESTAMP_FIELD]

    for field_index in range(TEMP_FIELD_START, TEMP_FIELD_END + 1):
        temp_number = field_index - TEMP_FIELD_START
        raw_value = fields[field_index]

        try:
            value = float(raw_value)
        except ValueError:
            continue

        current = maxima[temp_number]
        if current is None or value > current.value:
            maxima[temp_number] = MaxTemp(
                value=value,
                raw_value=raw_value,
                timestamp=timestamp,
            )


def report_lines_for_file(log_file: Path) -> list[str]:
    maxima: list[MaxTemp | None] = [None] * (TEMP_FIELD_END - TEMP_FIELD_START + 1)

    with log_file.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            update_maxima_from_line(maxima, line)

    log_id = file_id(log_file)
    lines: list[str] = []

    for index, maximum in enumerate(maxima, start=1):
        if maximum is None:
            continue
        lines.append(f"{log_id};{index};{maximum.raw_value};{maximum.timestamp}")

    return lines


def build_report(files: Iterable[Path]) -> list[str]:
    lines: list[str] = []

    for log_file in files:
        lines.extend(report_lines_for_file(log_file))

    return lines


def write_report_file(output_dir: Path, lines: list[str]) -> Path:
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    output_file = output_dir / f"max_temps_report-{timestamp}.dsv"
    output_text = "\n".join(lines)

    if output_text:
        output_text += "\n"

    output_file.write_text(output_text, encoding="utf-8")
    return output_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Find *_journal.log files in a path and report the maximum values "
            "of fields 13 to 17, using field 28 as timestamp."
        )
    )
    parser.add_argument(
        "path",
        type=Path,
        help="Directory containing *_journal.log files, or one *_journal.log file.",
    )
    parser.add_argument(
        "--output-to-file",
        action="store_true",
        help=(
            "Also write the console output to "
            "max_temps_report-<yyyy-mm-dd_HH-mm>.dsv."
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = args.path

    if not input_path.exists():
        print(f"Path not found: {input_path}")
        return 2

    files = iter_journal_files(input_path)
    lines = build_report(files)

    for line in lines:
        print(line)

    if args.output_to_file:
        output_dir = input_path.parent if input_path.is_file() else input_path
        output_file = write_report_file(output_dir, lines)
        print(f"Report written to: {output_file}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
