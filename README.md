# The Rebuild

182-day creator-builder playbook, context-first AI coach, and working back-room skills.

Code and plain writing got cheap. Distribution and income now sit in scarcer work: verified outcomes, owned attention, raw taste, live context, and offers people can trust. This repository helps you lock one problem, ship free tools, and sell a real offer over 182 days.

Start with the AI workflow. The CSV logs and dashboard are optional local utilities.

## Start here

1. Open this repo in Cursor, Claude Code, Codex, or another agent that can read `SKILL.md`.
2. If you have a ChatGPT, Claude, Grok, or Cursor export, redact it locally first, then extract the signal. Do not paste a raw export into a chat.
3. If you have no export handy, the coach falls back to memory, workspace files, and your profile, bio, or goals.
4. Read the **Assumption check**: 5 assumptions about your work, time leaks, bottleneck, problem, magnet, channel, and offer.
5. Answer the short verification questions. Only after you confirm or correct them does the coach write `my-rebuild-plan.md` or scaffold tools.

Web chat: copy `prompts/standalone-prompt.md` into ChatGPT, Claude, or Grok. Paste your bio, URL, goals, or a redacted signal summary under the prompt.

No cold interview. No blank-form start. No plan before the assumption check.

## Redact, then extract

```
python3 scripts/redact.py EXPORT --out work/redacted
python3 scripts/redact.py --scan work/redacted
python3 scripts/extract.py work/redacted --out work/signal
```

`scripts/redact.py` strips emails, phone numbers, API keys, addresses, and similar identifiers before anything is read. `scripts/extract.py` refuses files that fail the scan. It writes `work/signal/creator-builder-signal.md` with:

- tasks, skills, and projects you repeatedly use AI for
- repeated prompts ripe for the AI back room
- topics that could become Free Magnet 1 and Offer 1
- time leaks: unfinished projects and low-leverage loops

## Assumption check

The coach shows 5 assumptions:

1. What you currently build or do, and what you already use AI for
2. Where your time is leaking
3. Which of the 6 bottlenecks fits you
4. The #1 painful problem to build free tools for and publish around
5. Free Magnet 1, owned channel, and Offer 1

Then it stops and asks 4 to 6 short questions. Confirm with yes or a quick correction. Include how many real hours you can protect on a normal day and your bad-day minimum.

## Working back-room skills

These skills do the week's work with you:

| Skill | Job |
|---|---|
| `skills/repurpose/SKILL.md` | Turn 1 voice note, build log, or flagship piece into 5 daily posts and 1 weekly newsletter draft |
| `skills/magnet-builder/SKILL.md` | Turn 1 workflow you already know into a runnable free magnet in one session |
| `skills/sunday-review/SKILL.md` | Read the actual week and name what converted, what to cut, Monday's 90-minute deliverable, and the bad-day minimum |

The same files live under `.cursor/skills/`. Root coaching instructions live in `SKILL.md`, `.cursor/skills/the-rebuild/SKILL.md`, `AGENTS.md`, and `CLAUDE.md`.

## Unlock page in 10 minutes

Open `landing-page/index.html` in a browser, fill in the skill name, zip path, and channel links, then download `index.html`. Or edit the `SETTINGS` block in `landing-page/unlock-template.html` and rename that file.

5-step static deploy:

1. Edit settings, or download the builder file.
2. Zip your skill folder with `SKILL.md` inside.
3. Put `index.html` and the zip in the same folder.
4. Drop both on Cloudflare Pages, Netlify, or Vercel.
5. Share the link.

The page runs a 3-stage unlock: optional post link, follow or subscribe buttons, then a trust timer and zip download. Progress stays in `localStorage`. No login, no database, no CDN.

The timer is zero-setup and useful for X, YouTube, or Substack. It is not real verification. A static page always exposes the zip link. For strict gating, use a Telegram admin bot that sends the zip only after it checks channel membership.

Full notes: `landing-page/README.md`.

## The 182-day plan

Put 1 to 2 sharp hours a day into a barbell for 26 weeks.

- Back end: use AI for research, notes, scaffolding, first drafts, and repurposing.
- Front end: keep hooks, takes, build logs, and the final cut human.

| Days | Job | Target |
|---|---|---|
| 1 to 14 | Lock the morning block, keep the confirmed problem, open a public feed and an email list | Morning block, one problem, two pipes live |
| 15 to 60 | Wire the AI back room, ship Free Magnet 1 and 2 behind the email signup | Repeatable workflow, 2 free tools, steady signups |
| 61 to 120 | Weekly cadence plus one non-scrapable asset | 12 or more emails, 3 or more free tools, inbound replies |
| 121 to 182 | Ask the list, pre-sell 5 to 10 founding spots, cut with Sunday reviews | Validated paid offer and cash |

Weekly cadence from Day 61:

1. One flagship piece or free tool
2. Five short daily posts
3. One weekly email
4. Fifteen minutes a day of replies
5. Fifteen-minute Sunday review

Three rules:

1. Normal day is 90 minutes. A sick or wiped-out day is one rough outline or one short post.
2. If month two feels boring, change the scenery. Do not reset the clock.
3. Never miss two days in a row.

## Optional local utilities

Python 3.8 or newer. Standard library only.

```
git clone https://github.com/hoeeem/the-rebuild.git
cd the-rebuild
python3 scripts/audit_time.py data/time-audit.example.csv
python3 scripts/build_dashboard.py
```

Open `dashboard.html` in a browser. Until you add your own CSVs, the dashboard uses the example files and labels them as example data.

If you want the logs:

```
cp data/time-audit.template.csv data/time-audit.csv
cp data/streak-log.template.csv data/streak-log.csv
cp data/weekly-scorecard.template.csv data/weekly-scorecard.csv
```

Time audit: for each hour, mark `moved_goal`, `had_to_do`, and `genuinely_enjoyed`. A block that scores `no`, `no`, `no` is waste.

Streak log: `normal`, `bad-day`, or `miss`. The dashboard warns on two misses in a row.

Sunday scorecard: flagship, posts, email, subscribers, inbound, revenue, and what gets cut.

The dashboard is one offline HTML file: light and dark toggle, phase progress, reclaimed hours, scorecard, streak grid, and action cards.

## Templates

Use these after the plan exists, if you want a written worksheet:

- `templates/my-rebuild-plan.md`: structure for the personalised plan
- `templates/01-problem-and-barbell.md`: problem, bottlenecks, AI back room vs human front end
- `templates/02-free-magnet-spec.md`: Free Magnets 1, 2, and 3
- `templates/03-weekly-barbell-os.md`: weekly cadence and Sunday review
- `templates/04-offer-presell-playbook.md`: list question and founding-buyer tracker

## Tests

```
python3 -m unittest tests/test_scripts.py
```

## Licence

MIT. See `LICENSE`.
