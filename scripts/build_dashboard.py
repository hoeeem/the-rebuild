#!/usr/bin/env python3
"""Build a single-file offline HTML dashboard from the Rebuild CSV logs."""

from __future__ import annotations

import argparse
import csv
import html
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_time import audit as audit_time_log

PHASES = (
    {"id": "1-14", "start": 1, "end": 14, "name": "Clear the calendar and lock one problem"},
    {"id": "15-60", "start": 15, "end": 60, "name": "Build the Barbell"},
    {"id": "61-120", "start": 61, "end": 120, "name": "Build non-scrapable value"},
    {"id": "121-182", "start": 121, "end": 182, "name": "Sell verified outcomes"},
)
PLAN_DAYS = 182
MISS_MODES = {"miss", "missed"}
NORMAL_MODES = {"normal", "normal-day"}
BAD_MODES = {"bad-day", "bad", "badday"}


def display_path(path):
    path = Path(path)
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return path.name


def format_money(value):
    number = float(value or 0)
    if number.is_integer():
        return str(int(number))
    return f"{number:.2f}"


def read_csv(path):
    path = Path(path)
    if not path.exists():
        return []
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


def resolve_data_file(user_path, example_path):
    user_path = Path(user_path)
    example_path = Path(example_path)
    if user_path.exists():
        return user_path, False
    return example_path, True


def phase_for_day(day):
    for phase in PHASES:
        if phase["start"] <= day <= phase["end"]:
            return phase
    return PHASES[-1]


def parse_day(value, fallback):
    try:
        day = int(str(value).strip())
    except (TypeError, ValueError):
        return fallback
    return day


def normalise_mode(value):
    text = (value or "").strip().lower().replace("_", "-")
    if text in MISS_MODES:
        return "miss"
    if text in BAD_MODES:
        return "bad-day"
    if text in NORMAL_MODES:
        return "normal"
    return text


def load_streak(path):
    rows = read_csv(path)
    by_day = {}
    for index, row in enumerate(rows, start=1):
        day = parse_day(row.get("day"), index)
        if day < 1 or day > PLAN_DAYS:
            continue
        mode = normalise_mode(row.get("mode"))
        done = (row.get("done") or "").strip().lower()
        by_day[day] = {
            "day": day,
            "date": row.get("date", ""),
            "phase": row.get("phase") or phase_for_day(day)["id"],
            "mode": mode,
            "deliverable": row.get("deliverable", ""),
            "done": done,
            "notes": row.get("notes", ""),
            "logged": bool(mode or done or row.get("deliverable")),
        }
    days = []
    for day in range(1, PLAN_DAYS + 1):
        days.append(
            by_day.get(
                day,
                {
                    "day": day,
                    "date": "",
                    "phase": phase_for_day(day)["id"],
                    "mode": "",
                    "deliverable": "",
                    "done": "",
                    "notes": "",
                    "logged": False,
                },
            )
        )
    return days


def consecutive_miss_warnings(days):
    warnings = []
    previous = None
    for item in days:
        if item["mode"] == "miss":
            if previous is not None and item["day"] == previous["day"] + 1:
                warnings.append(
                    {
                        "first_day": previous["day"],
                        "second_day": item["day"],
                        "message": (
                            f"Days {previous['day']} and {item['day']} are both misses. "
                            "Never miss two days in a row. Show back up tomorrow morning."
                        ),
                    }
                )
            previous = item
        elif item["logged"]:
            previous = None
        else:
            previous = None
    return warnings


def current_day(days):
    logged = [item["day"] for item in days if item["logged"]]
    return max(logged) if logged else 0


def streak_stats(days):
    logged = [item for item in days if item["logged"]]
    normal = sum(1 for item in logged if item["mode"] == "normal")
    bad = sum(1 for item in logged if item["mode"] == "bad-day")
    misses = sum(1 for item in logged if item["mode"] == "miss")
    done = sum(1 for item in logged if item["done"] in {"yes", "y", "true", "1"})
    current = current_day(days)
    run = 0
    for item in reversed(days[:current] if current else []):
        if item["mode"] in {"normal", "bad-day"}:
            run += 1
        elif item["mode"] == "miss":
            break
        elif item["logged"]:
            break
        else:
            break
    phase = phase_for_day(current if current else 1)
    return {
        "current_day": current,
        "logged_days": len(logged),
        "normal_days": normal,
        "bad_days": bad,
        "miss_days": misses,
        "done_days": done,
        "current_run": run,
        "phase_id": phase["id"],
        "phase_name": phase["name"],
        "progress_pct": round((current / PLAN_DAYS) * 100, 1) if current else 0.0,
    }


def parse_number(value):
    text = (value or "").strip().replace(",", "").replace("$", "")
    if text == "":
        return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def truthy_shipped(value):
    return (value or "").strip().lower() in {"yes", "y", "true", "1", "shipped"}


def load_scorecard(path):
    rows = read_csv(path)
    weeks = []
    for index, row in enumerate(rows, start=1):
        week = parse_day(row.get("week"), index)
        logged = any(
            (row.get(key) or "").strip()
            for key in (
                "flagship_shipped",
                "daily_posts",
                "weekly_email",
                "new_subscribers",
                "inbound_dms_replies",
                "founding_buyer_revenue",
                "cut_next_week",
                "notes",
            )
        )
        weeks.append(
            {
                "week": week,
                "week_start": row.get("week_start", ""),
                "flagship_shipped": row.get("flagship_shipped", ""),
                "daily_posts": row.get("daily_posts", ""),
                "weekly_email": row.get("weekly_email", ""),
                "new_subscribers": row.get("new_subscribers", ""),
                "inbound_dms_replies": row.get("inbound_dms_replies", ""),
                "founding_buyer_revenue": row.get("founding_buyer_revenue", ""),
                "cut_next_week": row.get("cut_next_week", ""),
                "notes": row.get("notes", ""),
                "logged": logged,
            }
        )
    return weeks


def scorecard_stats(weeks):
    logged = [week for week in weeks if week["logged"]]
    return {
        "weeks_logged": len(logged),
        "flagships": sum(1 for week in logged if truthy_shipped(week["flagship_shipped"])),
        "daily_posts": int(sum(parse_number(week["daily_posts"]) for week in logged)),
        "emails": sum(1 for week in logged if truthy_shipped(week["weekly_email"])),
        "subscribers": int(sum(parse_number(week["new_subscribers"]) for week in logged)),
        "inbound": int(sum(parse_number(week["inbound_dms_replies"]) for week in logged)),
        "revenue": round(sum(parse_number(week["founding_buyer_revenue"]) for week in logged), 2),
    }


def wasted_breakdown(audit_result):
    buckets = {}
    for item in audit_result.get("wasted", []):
        name = item.get("activity") or "(unnamed block)"
        buckets[name] = buckets.get(name, 0.0) + float(item.get("hours") or 0)
    ranked = sorted(buckets.items(), key=lambda pair: (-pair[1], pair[0]))
    return [{"activity": name, "hours": round(hours, 2)} for name, hours in ranked]


def collect_state(time_path, streak_path, score_path, example_flags):
    audit_result = audit_time_log(time_path)
    days = load_streak(streak_path)
    weeks = load_scorecard(score_path)
    warnings = consecutive_miss_warnings(days)
    return {
        "using_example": example_flags,
        "any_example": any(example_flags.values()),
        "time_source": display_path(time_path),
        "streak_source": display_path(streak_path),
        "score_source": display_path(score_path),
        "audit": audit_result,
        "breakdown": wasted_breakdown(audit_result),
        "days": days,
        "weeks": weeks,
        "warnings": warnings,
        "streak": streak_stats(days),
        "score": scorecard_stats(weeks),
    }


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def render_phase_bar(state):
    current = state["streak"]["current_day"]
    parts = []
    for phase in PHASES:
        span = phase["end"] - phase["start"] + 1
        width = (span / PLAN_DAYS) * 100
        filled = 0.0
        if current >= phase["end"]:
            filled = 100.0
        elif current >= phase["start"]:
            filled = ((current - phase["start"] + 1) / span) * 100
        parts.append(
            "<div class='phase' style='width:{width:.3f}%'>"
            "<div class='phase-fill' style='width:{filled:.3f}%'></div>"
            "<div class='phase-label'>Days {start} to {end}</div>"
            "</div>".format(
                width=width,
                filled=filled,
                start=phase["start"],
                end=phase["end"],
            )
        )
    return "".join(parts)


def render_breakdown(state):
    rows = state["breakdown"]
    if not rows:
        return "<p class='muted'>No wasted blocks in this time log.</p>"
    max_hours = max(item["hours"] for item in rows) or 1
    items = []
    for item in rows:
        width = (item["hours"] / max_hours) * 100
        items.append(
            "<div class='bar-row'>"
            "<div class='bar-name'>{name}</div>"
            "<div class='bar-track'><div class='bar-fill' style='width:{width:.2f}%'></div></div>"
            "<div class='bar-hours'>{hours}h</div>"
            "</div>".format(name=esc(item["activity"]), width=width, hours=esc(item["hours"]))
        )
    return "".join(items)


def render_score_table(state):
    body = []
    for week in state["weeks"]:
        cls = "" if week["logged"] else " class='empty-row'"
        body.append(
            "<tr{cls}>"
            "<td>{week}</td>"
            "<td>{start}</td>"
            "<td>{flag}</td>"
            "<td>{posts}</td>"
            "<td>{email}</td>"
            "<td>{subs}</td>"
            "<td>{inbound}</td>"
            "<td>{rev}</td>"
            "<td>{cut}</td>"
            "</tr>".format(
                cls=cls,
                week=esc(week["week"]),
                start=esc(week["week_start"] or ""),
                flag=esc(week["flagship_shipped"] or ""),
                posts=esc(week["daily_posts"] or ""),
                email=esc(week["weekly_email"] or ""),
                subs=esc(week["new_subscribers"] or ""),
                inbound=esc(week["inbound_dms_replies"] or ""),
                rev=esc(week["founding_buyer_revenue"] or ""),
                cut=esc(week["cut_next_week"] or ""),
            )
        )
    return "".join(body)


def render_streak_grid(state):
    cells = []
    for item in state["days"]:
        mode = item["mode"] or "empty"
        title = f"Day {item['day']}"
        if item["mode"]:
            title += f": {item['mode']}"
        if item["deliverable"]:
            title += f" | {item['deliverable']}"
        cells.append(
            "<div class='cell {mode}' title='{title}'><span>{day}</span></div>".format(
                mode=esc(mode),
                title=esc(title),
                day=item["day"],
            )
        )
    return "".join(cells)


def render_warnings(state):
    if not state["warnings"]:
        return "<p class='ok'>No two-day miss streak. Keep the rule: never miss two days in a row.</p>"
    items = "".join(f"<li>{esc(item['message'])}</li>" for item in state["warnings"])
    return f"<div class='warn'><strong>Streak warning</strong><ul>{items}</ul></div>"


def example_banner(state):
    if not state["any_example"]:
        return ""
    labels = []
    if state["using_example"]["time"]:
        labels.append("time audit")
    if state["using_example"]["streak"]:
        labels.append("streak log")
    if state["using_example"]["score"]:
        labels.append("weekly scorecard")
    joined = ", ".join(labels)
    return (
        "<div class='banner'>Showing example data for: "
        + esc(joined)
        + ". Copy the templates in <code>data/</code>, fill your own CSVs, then rebuild.</div>"
    )


ACTION_CARDS = (
    {
        "title": "Tonight",
        "body": "Pick your one problem, block 90 minutes tomorrow morning, and start your 7-day time log.",
    },
    {
        "title": "Days 1 to 14",
        "body": "Log every hour for 7 days. Cut any block that fails all three tests. Lock 90 to 120 minutes first thing. Set up one public feed and one owned email list.",
    },
    {
        "title": "Days 15 to 60",
        "body": "Wire the AI back room. Keep hooks, takes, and the final cut human. Ship Free Magnet 1 in week 4 and Free Magnet 2 in week 8 behind the email signup.",
    },
    {
        "title": "Days 61 to 120",
        "body": "Each week: 1 flagship, 5 short posts, 1 email, 15 minutes of replies a day. Launch one non-scrapable asset.",
    },
    {
        "title": "Days 121 to 182",
        "body": "Ask the list for the most annoying unfixed problem. Pre-sell 5 to 10 founding spots. Run a 15-minute Sunday review and cut the bottom half.",
    },
    {
        "title": "Bad-day minimum",
        "body": "Normal day = 90 minutes. Sick or wiped-out day = one rough outline or one short post. Never miss two days in a row.",
    },
)


def render_cards():
    cards = []
    for index, card in enumerate(ACTION_CARDS, start=1):
        cards.append(
            "<article class='card action'>"
            "<h3>{title}</h3>"
            "<p id='card-{index}'>{body}</p>"
            "<button type='button' data-copy='card-{index}'>Copy</button>"
            "</article>".format(title=esc(card["title"]), body=esc(card["body"]), index=index)
        )
    return "".join(cards)


CSS = """
:root {
  --bg: #f4f5f7;
  --card: #ffffff;
  --text: #1b1f24;
  --muted: #5c6570;
  --line: #d9dee5;
  --accent: #1f6feb;
  --accent-soft: #dbe7fb;
  --ok: #0f7b4c;
  --warn-bg: #fff4e5;
  --warn-text: #8a4b08;
  --normal: #1f6feb;
  --bad: #c47b17;
  --miss: #c23b3b;
  --empty: #e6eaef;
  --shadow: 0 1px 2px rgba(16, 24, 40, 0.06);
  --font: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
html[data-theme="dark"] {
  --bg: #101317;
  --card: #181c22;
  --text: #e8edf2;
  --muted: #9aa6b2;
  --line: #2a313b;
  --accent: #6aa4ff;
  --accent-soft: #1c2c44;
  --ok: #3dbe86;
  --warn-bg: #3a2a14;
  --warn-text: #f0c48a;
  --normal: #6aa4ff;
  --bad: #e0a14a;
  --miss: #e06a6a;
  --empty: #2a313b;
  --shadow: none;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: var(--font);
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}
header, main { max-width: 1100px; margin: 0 auto; padding: 24px; }
header { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; }
h1 { margin: 0 0 8px; font-size: 1.8rem; }
h2 { margin: 0 0 12px; font-size: 1.15rem; }
h3 { margin: 0 0 8px; font-size: 1rem; }
p { margin: 0 0 12px; }
.muted { color: var(--muted); }
.banner, .warn, .ok, .card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  box-shadow: var(--shadow);
}
.banner { padding: 12px 16px; margin: 0 24px 8px; max-width: 1100px; margin-left: auto; margin-right: auto; }
.warn { padding: 12px 16px; background: var(--warn-bg); color: var(--warn-text); border-color: transparent; }
.ok { padding: 12px 16px; color: var(--ok); }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 16px 0 24px; }
.stat { padding: 16px; }
.stat .label { color: var(--muted); font-size: 0.85rem; }
.stat .value { font-size: 1.25rem; font-weight: 700; line-height: 1.3; }
.card { padding: 16px; margin-bottom: 16px; }
.phase-bar { display: flex; width: 100%; height: 18px; border-radius: 999px; overflow: hidden; background: var(--empty); }
.phase { position: relative; height: 100%; border-right: 1px solid var(--bg); }
.phase-fill { height: 100%; background: var(--accent); }
.phase-label { display: none; }
.legend { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; color: var(--muted); font-size: 0.9rem; }
.bar-row { display: grid; grid-template-columns: minmax(140px, 1.4fr) 3fr 56px; gap: 8px; align-items: center; margin-bottom: 8px; }
.bar-track { background: var(--empty); border-radius: 999px; height: 10px; overflow: hidden; }
.bar-fill { background: var(--accent); height: 100%; }
.bar-hours { text-align: right; color: var(--muted); }
table { width: 100%; border-collapse: collapse; font-size: 0.92rem; }
th, td { border-bottom: 1px solid var(--line); padding: 8px; text-align: left; vertical-align: top; }
th { color: var(--muted); font-weight: 600; }
.empty-row { color: var(--muted); }
.streak { display: grid; grid-template-columns: repeat(14, minmax(0, 1fr)); gap: 4px; }
.cell { aspect-ratio: 1; border-radius: 4px; background: var(--empty); color: transparent; font-size: 0; }
.cell.normal { background: var(--normal); }
.cell.bad-day { background: var(--bad); }
.cell.miss { background: var(--miss); }
.actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }
.action button, .theme-toggle {
  border: 1px solid var(--line);
  background: var(--accent-soft);
  color: var(--text);
  border-radius: 8px;
  padding: 6px 10px;
  cursor: pointer;
  font: inherit;
}
footer { max-width: 1100px; margin: 0 auto; padding: 0 24px 32px; color: var(--muted); }
@media (max-width: 720px) {
  header { flex-direction: column; }
  .streak { grid-template-columns: repeat(7, minmax(0, 1fr)); }
  .bar-row { grid-template-columns: 1fr; }
}
"""

JS = """
(function () {
  var root = document.documentElement;
  var stored = null;
  try { stored = localStorage.getItem("rebuild-theme"); } catch (err) { stored = null; }
  var theme = stored || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  root.setAttribute("data-theme", theme);
  var toggle = document.getElementById("theme-toggle");
  function syncLabel() {
    toggle.textContent = root.getAttribute("data-theme") === "dark" ? "Light mode" : "Dark mode";
  }
  syncLabel();
  toggle.addEventListener("click", function () {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("rebuild-theme", next); } catch (err) {}
    syncLabel();
  });
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var node = document.getElementById(button.getAttribute("data-copy"));
      var text = node ? node.textContent : "";
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text);
      }
      button.textContent = "Copied";
      setTimeout(function () { button.textContent = "Copy"; }, 1200);
    });
  });
})();
"""


def render_html(state):
    streak = state["streak"]
    audit = state["audit"]
    score = state["score"]
    payload = {
        "current_day": streak["current_day"],
        "warnings": state["warnings"],
        "wasted_hours_week": audit["wasted_hours_week"],
        "reclaimed_hours_182": audit["reclaimed_hours_182"],
    }
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>The Rebuild dashboard</title>
  <style>{css}</style>
</head>
<body>
  <header>
    <div>
      <h1>The Rebuild</h1>
      <p class="muted">182-day creator-builder dashboard. Offline. No tracking.</p>
    </div>
    <button class="theme-toggle" id="theme-toggle" type="button">Dark mode</button>
  </header>
  {banner}
  <main>
    <section class="grid">
      <div class="card stat"><div class="label">Current day</div><div class="value">{current} / 182</div></div>
      <div class="card stat"><div class="label">Phase</div><div class="value">{phase}</div></div>
      <div class="card stat"><div class="label">Reclaimed hours / 182 days</div><div class="value">{reclaimed}</div></div>
      <div class="card stat"><div class="label">Founding-buyer revenue</div><div class="value">${revenue}</div></div>
    </section>

    <section class="card">
      <h2>182-day phase progress</h2>
      <div class="phase-bar">{phase_bar}</div>
      <div class="legend">
        <span>Days 1 to 14: clear the calendar</span>
        <span>Days 15 to 60: build the Barbell</span>
        <span>Days 61 to 120: non-scrapable value</span>
        <span>Days 121 to 182: sell verified outcomes</span>
      </div>
      <p class="muted">Logged days: {logged}. Normal: {normal}. Bad-day: {bad}. Miss: {miss}. Current run: {run}.</p>
    </section>

    <section class="card">
      <h2>Streak rule</h2>
      {warnings}
    </section>

    <section class="card">
      <h2>Reclaimed hours</h2>
      <p>Wasted hours per week: <strong>{wasted_week}</strong>. Potential hours back over 182 days: <strong>{reclaimed}</strong>.</p>
      <p class="muted">A wasted block fails all three tests: moved the goal, had to be done, genuinely enjoyed.</p>
      {breakdown}
    </section>

    <section class="card">
      <h2>Weekly scorecard</h2>
      <p class="muted">15-minute Sunday review. Flagships shipped: {flagships}. Emails sent: {emails}. New subscribers: {subs}. Inbound: {inbound}.</p>
      <div style="overflow-x:auto">
        <table>
          <thead>
            <tr>
              <th>Week</th><th>Start</th><th>Flagship</th><th>Posts</th><th>Email</th>
              <th>Subscribers</th><th>Inbound</th><th>Revenue</th><th>Cut next week</th>
            </tr>
          </thead>
          <tbody>
            {score_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2>Normal vs bad-day streak</h2>
      <div class="legend">
        <span>Blue: normal day</span>
        <span>Amber: bad-day minimum</span>
        <span>Red: miss</span>
        <span>Grey: not logged yet</span>
      </div>
      <div class="streak">{grid}</div>
    </section>

    <section>
      <h2>Action cards</h2>
      <div class="actions">{cards}</div>
    </section>
  </main>
  <footer>Generated locally from CSV logs. Sources: {time_source}; {streak_source}; {score_source}.</footer>
  <script type="application/json" id="rebuild-data">{payload}</script>
  <script>{js}</script>
</body>
</html>
""".format(
        css=CSS,
        banner=example_banner(state),
        current=streak["current_day"] or 0,
        phase=esc(streak["phase_name"] if streak["current_day"] else "not started"),
        reclaimed=esc(audit["reclaimed_hours_182"]),
        revenue=esc(format_money(score["revenue"])),
        phase_bar=render_phase_bar(state),
        logged=streak["logged_days"],
        normal=streak["normal_days"],
        bad=streak["bad_days"],
        miss=streak["miss_days"],
        run=streak["current_run"],
        warnings=render_warnings(state),
        wasted_week=esc(audit["wasted_hours_week"]),
        breakdown=render_breakdown(state),
        flagships=score["flagships"],
        emails=score["emails"],
        subs=score["subscribers"],
        inbound=score["inbound"],
        score_rows=render_score_table(state),
        grid=render_streak_grid(state),
        cards=render_cards(),
        time_source=esc(state["time_source"]),
        streak_source=esc(state["streak_source"]),
        score_source=esc(state["score_source"]),
        payload=html.escape(json.dumps(payload), quote=False),
        js=JS,
    )


def default_paths(root):
    data = Path(root) / "data"
    time_path, time_example = resolve_data_file(data / "time-audit.csv", data / "time-audit.example.csv")
    streak_path, streak_example = resolve_data_file(data / "streak-log.csv", data / "streak-log.example.csv")
    score_path, score_example = resolve_data_file(
        data / "weekly-scorecard.csv", data / "weekly-scorecard.example.csv"
    )
    flags = {"time": time_example, "streak": streak_example, "score": score_example}
    return time_path, streak_path, score_path, flags


def build(root=None, output=None, time_csv=None, streak_csv=None, score_csv=None):
    root = Path(root or REPO_ROOT)
    if time_csv and streak_csv and score_csv:
        time_path = Path(time_csv)
        streak_path = Path(streak_csv)
        score_path = Path(score_csv)
        flags = {
            "time": time_path.name.endswith(".example.csv"),
            "streak": streak_path.name.endswith(".example.csv"),
            "score": score_path.name.endswith(".example.csv"),
        }
    else:
        time_path, streak_path, score_path, flags = default_paths(root)
        if time_csv:
            time_path = Path(time_csv)
            flags["time"] = False
        if streak_csv:
            streak_path = Path(streak_csv)
            flags["streak"] = False
        if score_csv:
            score_path = Path(score_csv)
            flags["score"] = False

    for path in (time_path, streak_path, score_path):
        if not path.exists():
            raise FileNotFoundError(f"Missing data file: {path}")

    state = collect_state(time_path, streak_path, score_path, flags)
    html_text = render_html(state)
    output_path = Path(output or (root / "dashboard.html"))
    output_path.write_text(html_text, encoding="utf-8")
    return output_path, state


def build_parser():
    parser = argparse.ArgumentParser(description="Build the offline Rebuild dashboard.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Repository root")
    parser.add_argument("--output", default=None, help="Output HTML path (default: dashboard.html)")
    parser.add_argument("--time-csv", default=None, help="Override time-audit CSV")
    parser.add_argument("--streak-csv", default=None, help="Override streak-log CSV")
    parser.add_argument("--score-csv", default=None, help="Override weekly-scorecard CSV")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        output_path, state = build(
            root=args.root,
            output=args.output,
            time_csv=args.time_csv,
            streak_csv=args.streak_csv,
            score_csv=args.score_csv,
        )
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Wrote {output_path}")
    if state["any_example"]:
        print("Example data was used for one or more logs. Fill the templates in data/ for your own run.")
    if state["warnings"]:
        print("Streak warning: never miss two days in a row.")
        for item in state["warnings"]:
            print(f"- {item['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
