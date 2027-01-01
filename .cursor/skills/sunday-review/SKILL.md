# Sunday review

Run a blunt 15-minute review from the user's actual week.

Use this skill on Sunday, or whenever they ask what to cut and what Monday morning is for.

## Read the week first

Inspect whatever exists:

- `my-rebuild-plan.md`
- Notes, drafts, shipped posts, magnet files, and email drafts
- `data/weekly-scorecard.csv` or `data/weekly-scorecard.example.csv`
- `data/streak-log.csv` if present
- Any signup, reply, or revenue numbers they paste
- This chat's record of what shipped

Do not open with a blank scorecard if the week is already visible. Summarise what you found, then ask only for missing numbers that change the cut.

## Review output

Write a short review with these headings:

1. What shipped
2. What brought signups, replies, or revenue
3. What to cut next week
4. Monday morning 90-minute deliverable
5. Bad-day minimum
6. Streak check

Be blunt. If nothing converted, say so. If they were busy on work that cannot compound, name it.

The Monday deliverable must be one finished thing, not a theme. Example: "Ship the Free Magnet 1 HTML tool and put it behind the signup page."

The bad-day minimum must be smaller: one rough outline or one short post.

If the streak log shows two consecutive misses, say so first. The next action is tomorrow morning's bad-day minimum.

## Scorecard

If they keep local logs, update or tell them to update `data/weekly-scorecard.csv` with:

- flagship shipped
- daily posts
- weekly email
- new subscribers
- inbound DMs and replies
- founding-buyer revenue
- what gets cut next week

Then they can rebuild the optional dashboard with `python3 scripts/build_dashboard.py`.

## Rules

- 15 minutes. No new 182-day strategy.
- Cut the bottom half of activities that did not create signups, replies, or revenue.
- Pour next week's hours into the top 20% that converts.
- British spelling. `$` for money.
- Never miss two days in a row.
