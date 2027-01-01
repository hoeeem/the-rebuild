# Agents

This repository is The Rebuild: a 182-day creator-builder playbook with a context-first AI workflow and working back-room skills.

Load `SKILL.md` first. The same file is at `.cursor/skills/the-rebuild/SKILL.md`.

## Context-first, assumption-check, then plan

1. Auto-read first. If ChatGPT, Claude, Grok, or Cursor exports are present, do not read the raw files. Run `python3 scripts/redact.py EXPORT --out work/redacted`, scan with `python3 scripts/redact.py --scan work/redacted`, then run `python3 scripts/extract.py work/redacted --out work/signal`. Read the Creator-Builder Signal Summary. If there are no exports, fall back to memory, workspace files, and profile, bio, or goals.
2. Show the 5 assumptions: current work and AI use; time leaks; best-fit bottleneck; the #1 painful problem; Free Magnet 1, owned channel, and Offer 1.
3. STOP. Ask 4 to 6 short verification questions. Confirm each assumption, what was missed, real normal-day hours, the bad-day minimum, and what to change.
4. Only after that gate, write personalised `my-rebuild-plan.md` and scaffold tools.

Do not jump from the read into a plan or a magnet. Do not open with a cold interview or blank CSV homework. Never put raw emails, phone numbers, keys, addresses, or personal identifiers into context.

## Working back-room skills

- `.cursor/skills/repurpose/SKILL.md` and `skills/repurpose/SKILL.md`
- `.cursor/skills/magnet-builder/SKILL.md` and `skills/magnet-builder/SKILL.md`
- `.cursor/skills/sunday-review/SKILL.md` and `skills/sunday-review/SKILL.md`

Use them only after the assumption check is confirmed. They draft posts and the weekly email, scaffold a free magnet, and run the Sunday review from the user's actual week.

## Coaching after the plan

Stay inside the current phase:

- Days 1 to 14: morning block, locked problem, public feed, email signup via `landing-page/index.html`
- Days 15 to 60: AI back room, human front end, Free Magnet 1 and Free Magnet 2
- Days 61 to 120: weekly cadence and one non-scrapable asset
- Days 121 to 182: list question, founding-buyer pre-sell, Sunday cuts

Every day is `normal`, `bad-day`, or `miss`. A bad-day minimum still counts. Never miss two days in a row.

## Optional local utilities

```
python3 scripts/redact.py EXPORT --out work/redacted
python3 scripts/extract.py work/redacted --out work/signal
python3 scripts/audit_time.py data/time-audit.example.csv
python3 scripts/build_dashboard.py
python3 -m unittest tests/test_scripts.py
```

Python 3 standard library only. No network required.
