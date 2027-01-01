#!/usr/bin/env python3
"""Parse a 7-day time-audit CSV and flag blocks that fail all three cut tests."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

YES = {"yes", "y", "true", "1"}
NO = {"no", "n", "false", "0"}
REQUIRED = ("moved_goal", "had_to_do", "genuinely_enjoyed")
DAYS_IN_PLAN = 182
DAYS_IN_WEEK = 7


def normalise_flag(value):
    text = (value or "").strip().lower()
    if text in YES:
        return "yes"
    if text in NO:
        return "no"
    if text == "":
        return ""
    return text


def parse_hours(row):
    raw = (row.get("hours") or row.get("duration_hours") or "").strip()
    if raw:
        try:
            hours = float(raw)
        except ValueError:
            hours = 1.0
        return hours if hours > 0 else 1.0
    return 1.0


def load_rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return []
        rows = []
        for raw in reader:
            if raw is None:
                continue
            if not any((value or "").strip() for value in raw.values()):
                continue
            rows.append({key: (value or "").strip() for key, value in raw.items() if key})
        return rows


def is_wasted(row):
    flags = [normalise_flag(row.get(name, "")) for name in REQUIRED]
    return flags == ["no", "no", "no"]


def audit(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Time audit file not found: {path}")

    rows = load_rows(path)
    wasted = []
    kept_hours = 0.0
    wasted_hours = 0.0
    logged_hours = 0.0
    incomplete = 0

    for index, row in enumerate(rows, start=1):
        hours = parse_hours(row)
        logged_hours += hours
        flags = [normalise_flag(row.get(name, "")) for name in REQUIRED]
        if any(flag == "" for flag in flags):
            incomplete += 1
            kept_hours += hours
            continue
        if is_wasted(row):
            wasted_hours += hours
            wasted.append(
                {
                    "row": index,
                    "day": row.get("day", ""),
                    "date": row.get("date", ""),
                    "hour": row.get("hour", ""),
                    "activity": row.get("activity", ""),
                    "hours": hours,
                    "moved_goal": "no",
                    "had_to_do": "no",
                    "genuinely_enjoyed": "no",
                    "notes": row.get("notes", ""),
                }
            )
        else:
            kept_hours += hours

    unique_days = {row.get("day") or row.get("date") for row in rows if row.get("day") or row.get("date")}
    day_count = len(unique_days) if unique_days else (1 if rows else 0)
    if day_count >= DAYS_IN_WEEK:
        wasted_hours_week = wasted_hours
    elif day_count > 0:
        wasted_hours_week = wasted_hours * (DAYS_IN_WEEK / day_count)
    else:
        wasted_hours_week = 0.0

    reclaimed_182 = wasted_hours_week * (DAYS_IN_PLAN / DAYS_IN_WEEK)

    return {
        "source": str(path),
        "blocks_logged": len(rows),
        "days_logged": day_count,
        "hours_logged": round(logged_hours, 2),
        "incomplete_blocks": incomplete,
        "wasted_blocks": len(wasted),
        "wasted_hours": round(wasted_hours, 2),
        "wasted_hours_week": round(wasted_hours_week, 2),
        "kept_hours": round(kept_hours, 2),
        "reclaimed_hours_182": round(reclaimed_182, 2),
        "cut_rule": "Cut any block that fails all three tests: moved_goal, had_to_do, genuinely_enjoyed.",
        "wasted": wasted,
    }


def format_summary(result):
    lines = [
        "Time audit summary",
        "==================",
        f"Source: {result['source']}",
        f"Blocks logged: {result['blocks_logged']}",
        f"Days logged: {result['days_logged']}",
        f"Hours logged: {result['hours_logged']}",
        f"Incomplete blocks (missing a yes/no): {result['incomplete_blocks']}",
        f"Blocks failing all three tests: {result['wasted_blocks']}",
        f"Wasted hours in this log: {result['wasted_hours']}",
        f"Wasted hours per week: {result['wasted_hours_week']}",
        f"Hours kept: {result['kept_hours']}",
        f"Potential hours reclaimed over 182 days: {result['reclaimed_hours_182']}",
        "",
        "Cut rule: a block stays only if it moved the goal, had to be done, or was genuinely enjoyed.",
        "A block that scores no, no, no is waste.",
        "",
    ]
    if result["wasted"]:
        lines.append("Wasted blocks")
        lines.append("-------------")
        for item in result["wasted"]:
            stamp = " ".join(part for part in (item["day"] and f"day {item['day']}", item["date"], item["hour"]) if part)
            activity = item["activity"] or "(no activity named)"
            lines.append(f"- {stamp}: {activity} ({item['hours']}h)")
    else:
        lines.append("No wasted blocks found.")
    lines.append("")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Audit a 7-day hour-by-hour time log and flag wasted blocks."
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        default="data/time-audit.example.csv",
        help="Path to the time-audit CSV (default: data/time-audit.example.csv)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the JSON summary instead of the terminal summary",
    )
    parser.add_argument(
        "--json-out",
        metavar="PATH",
        help="Write the JSON summary to PATH",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    path = Path(args.csv_path)
    try:
        result = audit(path)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except csv.Error as exc:
        print(f"Could not parse CSV: {exc}", file=sys.stderr)
        return 1

    if args.json_out:
        out = Path(args.json_out)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_summary(result), end="")
        print("JSON summary")
        print("------------")
        compact = {key: value for key, value in result.items() if key != "wasted"}
        compact["wasted_preview"] = result["wasted"][:10]
        print(json.dumps(compact, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
