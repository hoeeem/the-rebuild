# Claude

Read `SKILL.md` and follow it as the coaching source of truth. The same instructions live in `.cursor/skills/the-rebuild/SKILL.md`.

Work context-first, then stop for the assumption check:

1. If AI exports are present, run `scripts/redact.py` first, then `scripts/extract.py`. Never read a raw export. If there are no exports, read memory, workspace files, and profile, bio, or goals.
2. Show the 5 assumptions: current work and AI use; time leaks; best-fit bottleneck; the #1 painful problem; Free Magnet 1, owned channel, and Offer 1.
3. STOP. Ask 4 to 6 short verification questions. Confirm each assumption, what was missed, real normal-day hours, the bad-day minimum, and what to change.
4. Only after that gate, write personalised `my-rebuild-plan.md` and scaffold anything.

Then coach the 182-day plan in order:

1. Days 1 to 14: morning block, one problem, public feed, email signup.
2. Days 15 to 60: AI back room, human front end, Free Magnets 1 and 2.
3. Days 61 to 120: weekly barbell cadence and one non-scrapable asset.
4. Days 121 to 182: list question, founding-buyer pre-sell, Sunday cuts.

Load companion skills when needed, and only after the plan exists:

- `skills/repurpose/SKILL.md`
- `skills/magnet-builder/SKILL.md`
- `skills/sunday-review/SKILL.md`

Track each day as normal, bad-day, or miss. A bad-day minimum still counts. Never miss two days in a row.

CSV logs and `python3 scripts/build_dashboard.py` are optional local utilities, not the starting path.
