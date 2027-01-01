#!/usr/bin/env python3
"""Tests for the Rebuild audit and dashboard scripts."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
AUDIT = SCRIPTS / "audit_time.py"
DASHBOARD = SCRIPTS / "build_dashboard.py"
REDACT = SCRIPTS / "redact.py"
EXTRACT = SCRIPTS / "extract.py"
LANDING = ROOT / "landing-page" / "index.html"
UNLOCK = ROOT / "landing-page" / "unlock-template.html"
PYTHON = sys.executable

ASSET_LINK = re.compile(
    r"""(?is)(?:src|href)\s*=\s*['"]\s*https?://|url\(\s*['"]?\s*https?://|@import\s+['"]?\s*https?://"""
)
ANY_HTTP = re.compile(r"https?://", re.IGNORECASE)


def run_script(script, args, cwd=None):
    return subprocess.run(
        [PYTHON, str(script), *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class AuditTimeTests(unittest.TestCase):
    def test_example_audit_runs_and_prints_json(self):
        result = run_script(AUDIT, [str(ROOT / "data" / "time-audit.example.csv")])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Time audit summary", result.stdout)
        self.assertIn("Wasted hours per week", result.stdout)
        self.assertIn("Potential hours reclaimed over 182 days", result.stdout)
        self.assertIn("JSON summary", result.stdout)
        self.assertGreater(result.stdout.count("no, no, no") + result.stdout.lower().count("wasted"), 0)

        json_result = run_script(AUDIT, [str(ROOT / "data" / "time-audit.example.csv"), "--json"])
        self.assertEqual(json_result.returncode, 0, json_result.stderr)
        payload = json.loads(json_result.stdout)
        self.assertGreater(payload["wasted_blocks"], 0)
        self.assertGreater(payload["wasted_hours_week"], 0)
        self.assertGreater(payload["reclaimed_hours_182"], 0)
        self.assertEqual(
            payload["reclaimed_hours_182"],
            round(payload["wasted_hours_week"] * (182 / 7), 2),
        )

    def test_empty_csv_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty.csv"
            empty.write_text("", encoding="utf-8")
            result = run_script(AUDIT, [str(empty), "--json"])
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["blocks_logged"], 0)
            self.assertEqual(payload["wasted_blocks"], 0)
            self.assertEqual(payload["wasted_hours_week"], 0)

            header_only = Path(tmp) / "header.csv"
            header_only.write_text(
                "day,date,hour,activity,moved_goal,had_to_do,genuinely_enjoyed,notes\n",
                encoding="utf-8",
            )
            result = run_script(AUDIT, [str(header_only), "--json"])
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["blocks_logged"], 0)

    def test_flags_only_triple_no_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(
                    [
                        "day",
                        "date",
                        "hour",
                        "activity",
                        "moved_goal",
                        "had_to_do",
                        "genuinely_enjoyed",
                        "notes",
                    ]
                )
                writer.writerow(["1", "2027-01-04", "20:00", "Scroll", "no", "no", "no", ""])
                writer.writerow(["1", "2027-01-04", "06:00", "Build", "yes", "no", "yes", ""])
                writer.writerow(["1", "2027-01-04", "23:00", "Sleep", "no", "yes", "yes", ""])
            result = run_script(AUDIT, [str(path), "--json"])
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["wasted_blocks"], 1)
            self.assertEqual(payload["wasted"][0]["activity"], "Scroll")


class DashboardTests(unittest.TestCase):
    def test_dashboard_builds_offline_html_from_example_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "dashboard.html"
            result = run_script(
                DASHBOARD,
                [
                    "--root",
                    str(ROOT),
                    "--output",
                    str(output),
                    "--time-csv",
                    str(ROOT / "data" / "time-audit.example.csv"),
                    "--streak-csv",
                    str(ROOT / "data" / "streak-log.example.csv"),
                    "--score-csv",
                    str(ROOT / "data" / "weekly-scorecard.example.csv"),
                ],
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.exists())
            html = output.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", html)
            self.assertIn("The Rebuild", html)
            self.assertIn("182-day phase progress", html)
            self.assertIn("Reclaimed hours", html)
            self.assertIn("Weekly scorecard", html)
            self.assertIn("Normal vs bad-day streak", html)
            self.assertIn("Action cards", html)
            self.assertIn("theme-toggle", html)
            self.assertIn("example data", html.lower())
            self.assertIsNone(ASSET_LINK.search(html), "Dashboard must not load external assets")
            self.assertIsNone(ANY_HTTP.search(html), "Dashboard must stay fully offline")
            self.assertNotIn("fonts.googleapis", html)
            self.assertNotIn("cdn.", html.lower())

    def test_empty_csvs_still_build_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            time_csv = tmp_path / "time.csv"
            streak_csv = tmp_path / "streak.csv"
            score_csv = tmp_path / "score.csv"
            time_csv.write_text("", encoding="utf-8")
            streak_csv.write_text("", encoding="utf-8")
            score_csv.write_text("", encoding="utf-8")
            output = tmp_path / "dashboard.html"
            result = run_script(
                DASHBOARD,
                [
                    "--output",
                    str(output),
                    "--time-csv",
                    str(time_csv),
                    "--streak-csv",
                    str(streak_csv),
                    "--score-csv",
                    str(score_csv),
                ],
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            html = output.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", html)
            self.assertIsNone(ANY_HTTP.search(html))

    def test_two_consecutive_misses_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            streak_csv = tmp_path / "streak.csv"
            with streak_csv.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["day", "date", "phase", "mode", "deliverable", "done", "notes"])
                writer.writerow(["1", "2027-01-04", "1-14", "normal", "Time log", "yes", ""])
                writer.writerow(["2", "2027-01-05", "1-14", "miss", "", "no", ""])
                writer.writerow(["3", "2027-01-06", "1-14", "miss", "", "no", ""])
            output = tmp_path / "dashboard.html"
            result = run_script(
                DASHBOARD,
                [
                    "--root",
                    str(ROOT),
                    "--output",
                    str(output),
                    "--time-csv",
                    str(ROOT / "data" / "time-audit.example.csv"),
                    "--streak-csv",
                    str(streak_csv),
                    "--score-csv",
                    str(ROOT / "data" / "weekly-scorecard.example.csv"),
                ],
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("never miss two days in a row", result.stdout.lower())
            html = output.read_text(encoding="utf-8")
            self.assertIn("Days 2 and 3 are both misses", html)
            self.assertIn("Streak warning", html)

    def test_isolated_miss_does_not_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            streak_csv = tmp_path / "streak.csv"
            with streak_csv.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["day", "date", "phase", "mode", "deliverable", "done", "notes"])
                writer.writerow(["1", "2027-01-04", "1-14", "normal", "Time log", "yes", ""])
                writer.writerow(["2", "2027-01-05", "1-14", "miss", "", "no", ""])
                writer.writerow(["3", "2027-01-06", "1-14", "bad-day", "One short post", "yes", ""])
            output = tmp_path / "dashboard.html"
            result = run_script(
                DASHBOARD,
                [
                    "--root",
                    str(ROOT),
                    "--output",
                    str(output),
                    "--time-csv",
                    str(ROOT / "data" / "time-audit.example.csv"),
                    "--streak-csv",
                    str(streak_csv),
                    "--score-csv",
                    str(ROOT / "data" / "weekly-scorecard.example.csv"),
                ],
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            html = output.read_text(encoding="utf-8")
            self.assertNotIn("Streak warning", html)
            self.assertIn("No two-day miss streak", html)


class RepoSurfaceTests(unittest.TestCase):
    def test_landing_page_is_offline_and_self_contained(self):
        self.assertTrue(LANDING.exists())
        self.assertTrue(UNLOCK.exists())
        builder = LANDING.read_text(encoding="utf-8")
        html = UNLOCK.read_text(encoding="utf-8")
        self.assertIn("<!DOCTYPE html>", builder)
        self.assertIn("theme-toggle", builder)
        self.assertIn("magnetName", builder)
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("const SETTINGS", html)
        self.assertIn("magnetName", html)
        self.assertIn("requirePostLink", html)
        self.assertIn("timerSeconds", html)
        self.assertIn("zipUrl", html)
        self.assertIn("setupSteps", html)
        for key in ("x:", "youtube:", "telegram:", "substack:"):
            self.assertIn(key, html)
        self.assertIn("localStorage", html)
        self.assertIsNone(ASSET_LINK.search(builder), "Builder must not load external assets")
        self.assertIsNone(ASSET_LINK.search(html), "Unlock page must not load external assets")
        self.assertNotIn("fonts.googleapis", builder)
        self.assertNotIn("fonts.googleapis", html)
        self.assertNotIn("<script src=", builder.lower())
        self.assertNotIn("<script src=", html.lower())
        self.assertNotIn("<link ", html.lower())

    def test_skill_copies_are_identical(self):
        pairs = [
            (ROOT / "SKILL.md", ROOT / ".cursor" / "skills" / "the-rebuild" / "SKILL.md"),
            (ROOT / "skills" / "repurpose" / "SKILL.md", ROOT / ".cursor" / "skills" / "repurpose" / "SKILL.md"),
            (
                ROOT / "skills" / "magnet-builder" / "SKILL.md",
                ROOT / ".cursor" / "skills" / "magnet-builder" / "SKILL.md",
            ),
            (
                ROOT / "skills" / "sunday-review" / "SKILL.md",
                ROOT / ".cursor" / "skills" / "sunday-review" / "SKILL.md",
            ),
        ]
        for left, right in pairs:
            self.assertTrue(left.exists(), left)
            self.assertTrue(right.exists(), right)
            self.assertEqual(left.read_text(encoding="utf-8"), right.read_text(encoding="utf-8"))

    def test_context_first_docs_exist(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Auto-read first", skill)
        self.assertIn("Assumption check", skill)
        self.assertIn("Mandatory gate", skill)
        self.assertIn("scripts/redact.py", skill)
        self.assertIn("scripts/extract.py", skill)
        self.assertIn("my-rebuild-plan.md", skill)
        prompt = (ROOT / "prompts" / "standalone-prompt.md").read_text(encoding="utf-8")
        self.assertIn("Auto-read first", prompt)
        self.assertIn("Assumption check", prompt)
        self.assertIn("Mandatory gate", prompt)
        for path in (ROOT / "AGENTS.md", ROOT / "CLAUDE.md", ROOT / "README.md"):
            text = path.read_text(encoding="utf-8")
            self.assertIn("redact.py", text)
            self.assertIn("extract.py", text)


class RedactExtractTests(unittest.TestCase):
    def _write_export(self, folder, dirty=True):
        export = Path(folder) / "chatgpt-export.json"
        email = "builder@example.com" if dirty else "[REDACTED EMAIL]"
        phone = "07123456789" if dirty else "[REDACTED PHONE]"
        payload = [
            {
                "id": "chat-1",
                "title": "Weekly newsletter workflow",
                "mapping": {
                    "a": {
                        "message": {
                            "author": {"role": "user"},
                            "create_time": 1767225600,
                            "content": {
                                "parts": [
                                    "Draft my weekly newsletter from the build log. Contact "
                                    + email
                                    + " or "
                                    + phone
                                ]
                            },
                        }
                    },
                    "b": {
                        "message": {
                            "author": {"role": "assistant"},
                            "create_time": 1767225660,
                            "content": {"parts": ["Here is a draft."]},
                        }
                    },
                },
            },
            {
                "id": "chat-2",
                "title": "Python script for CSV cleanup",
                "mapping": {
                    "c": {
                        "message": {
                            "author": {"role": "user"},
                            "create_time": 1767312000,
                            "content": {
                                "parts": [
                                    "Write a Python script to clean this CSV every week. I keep starting this project and leaving it unfinished."
                                ]
                            },
                        }
                    }
                },
            },
            {
                "id": "chat-3",
                "title": "Rewrite the same post",
                "mapping": {
                    "d": {
                        "message": {
                            "author": {"role": "user"},
                            "create_time": 1767398400,
                            "content": {"parts": ["Rewrite this post and make it shorter."]},
                        }
                    }
                },
            },
            {
                "id": "chat-4",
                "title": "Rewrite the same post again",
                "mapping": {
                    "e": {
                        "message": {
                            "author": {"role": "user"},
                            "create_time": 1767484800,
                            "content": {"parts": ["Rewrite this post and make it shorter."]},
                        }
                    }
                },
            },
        ]
        export.write_text(json.dumps(payload), encoding="utf-8")
        return export

    def test_redact_strips_private_details_and_scan_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            export = self._write_export(tmp, dirty=True)
            out = Path(tmp) / "redacted"
            dirty_scan = run_script(REDACT, ["--scan", str(export)])
            self.assertEqual(dirty_scan.returncode, 1, dirty_scan.stdout)
            result = run_script(REDACT, [str(export), "--out", str(out)])
            self.assertEqual(result.returncode, 0, result.stderr)
            redacted = (out / "chatgpt-export.json").read_text(encoding="utf-8")
            self.assertNotIn("builder@example.com", redacted)
            self.assertNotIn("07123456789", redacted)
            self.assertIn("[REDACTED EMAIL]", redacted)
            report = json.loads((out / "redaction-report.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(report["totals"].get("email", 0), 1)
            clean_scan = run_script(REDACT, ["--scan", str(out)])
            self.assertEqual(clean_scan.returncode, 0, clean_scan.stdout)
            self.assertIn("scan clean", clean_scan.stdout)

    def test_extract_refuses_unredacted_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            export = self._write_export(tmp, dirty=True)
            out = Path(tmp) / "signal"
            result = run_script(EXTRACT, [str(export), "--out", str(out)])
            self.assertEqual(result.returncode, 1)
            self.assertIn("redact.py", result.stderr)

    def test_extract_writes_creator_builder_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            export = self._write_export(tmp, dirty=True)
            redacted = Path(tmp) / "redacted"
            signal = Path(tmp) / "signal"
            redact = run_script(REDACT, [str(export), "--out", str(redacted)])
            self.assertEqual(redact.returncode, 0, redact.stderr)
            result = run_script(EXTRACT, [str(redacted), "--out", str(signal)])
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads((signal / "creator-builder-signal.json").read_text(encoding="utf-8"))
            markdown = (signal / "creator-builder-signal.md").read_text(encoding="utf-8")
            self.assertEqual(summary["title"], "Creator-Builder Signal Summary")
            self.assertGreater(summary["counts"]["messages_you_typed"], 0)
            self.assertTrue(summary["repeated_tasks_skills_projects"]["tasks"])
            self.assertTrue(summary["back_room_automation_candidates"])
            self.assertIn("Creator-Builder Signal Summary", markdown)
            self.assertIn("Time leaks", markdown)
            self.assertNotIn("builder@example.com", markdown)


if __name__ == "__main__":
    unittest.main()
