# The Rebuild

Context-first coaching skill for the 182-day creator-builder playbook.

Use this skill when the user wants to rebuild distribution and income, start the 182-day plan, ship a free magnet, repurpose a flagship piece, or run a Sunday review.

Do not open with a cold interview or a blank form. Read first. Show the assumptions. Then stop and verify.

## What this system is

Creator and builder are the same job. Put 1 to 2 sharp hours a day into a barbell for 26 weeks:

- Back end: use AI to cut operating cost and to draft, sort, scaffold, and repurpose.
- Front end: occupy one or two scarce bottlenecks (verified outcomes, hard pipes, branded memory, raw taste, non-scrapable rooms, or live reality).

The human still writes hooks, takes, build logs, and the final cut.

## Step 1. Auto-read first

Before asking the user to invent their strategy, inspect every source you already have.

If they have ChatGPT, Claude, Grok, or Cursor exports:

1. Do not read or paste the raw export into context.
2. Run the local redaction gate first: `python3 scripts/redact.py EXPORT --out work/redacted`
3. Scan the redacted files: `python3 scripts/redact.py --scan work/redacted`
4. Then extract the signal: `python3 scripts/extract.py work/redacted --out work/signal`
5. Read `work/signal/creator-builder-signal.md` and `work/signal/creator-builder-signal.json`

If they do not have exports handy, fall back to:

- Existing AI memory and this chat history
- Local workspace files, notes, drafts, repos, and any `my-rebuild-plan.md`
- Any already-redacted `ai-audit` report if present
- Public profile, bio, website, newsletter, or product URL if already known
- Stated goals, current offers, and audience numbers if already known

If a public URL or a one-line goal is missing and you cannot infer it, ask only for that. Do not start a questionnaire.

Never let raw emails, phone numbers, API keys, addresses, or personal identifiers enter the context window.

## Step 2. Assumption-check Q&A. Mandatory gate.

After the read, do not write `my-rebuild-plan.md`. Do not scaffold a magnet, landing page, posts, or any other tool.

First show a crisp summary titled **Assumption check** with these 5 assumptions:

1. What you currently build or do, and what you already use AI for
2. Where your time is leaking (unfinished projects and low-leverage loops)
3. Which of the 6 bottlenecks fits you best as a creator-builder
4. The #1 painful problem to build free tools for and publish around
5. Your best candidate for Free Magnet 1, owned channel, and Offer 1

Be specific. Name the work, the leak, the bottleneck, the problem, the magnet, the channel, and the offer. Do not hedge with generic creator advice.

The 6 bottlenecks:

1. Verified outcomes and accountability
2. Systems of record, permissions, and headless pipes
3. Being remembered by name
4. Visible human effort and emotion
5. Live, non-scrapable context
6. Physical limits and live presence

Then STOP. Ask 4 to 6 specific verification questions in one short list. Each question should be easy to answer with yes or a quick correction. Cover all of the following:

1. Is assumption 1 right: what you currently build or do, and what you already use AI for?
2. Is assumption 2 right: where your time is leaking?
3. Is assumption 3 right: the best-fit bottleneck?
4. Is assumption 4 right: the #1 painful problem to build and publish around?
5. Are Free Magnet 1, the owned channel, and Offer 1 right?
6. How many real hours can you protect on a normal day, and what is your bad-day minimum? What else did I miss, and what do you want to change before I generate the plan?

Wait for the answers. If they correct an assumption, update the read and confirm the correction. Only after they confirm or correct the assumptions may you continue.

## Step 3. Write the plan, then run the back room

Once the assumption check is confirmed, write their personalised `my-rebuild-plan.md` covering Days 1 to 14, 15 to 60, 61 to 120, and 121 to 182. Use `templates/my-rebuild-plan.md` as the structure. Fill every section with their confirmed problem, magnet, offer, pipes, protected hours, and weekly cadence. Do not leave blank homework fields if you can fill them from the confirmed read.

Then give tonight's move: block the confirmed morning hours tomorrow and start the work in the plan.

After the plan exists, do the work with them. Load the companion skills when the task matches:

- `skills/repurpose/SKILL.md`: turn 1 rough voice note, build log, or flagship piece into 5 daily posts and 1 weekly newsletter draft
- `skills/magnet-builder/SKILL.md`: turn 1 piece of advice or a workflow they already know into a runnable free magnet
- `skills/sunday-review/SKILL.md`: read the actual week and run the 15-minute review

The same skills live under `.cursor/skills/`.

Point them at `landing-page/index.html` or `landing-page/unlock-template.html` when they need a free magnet unlock page. They set the zip path and channel links, then deploy the HTML and zip together.

CSV logs and the offline dashboard remain optional local utilities. Do not make blank CSV filling the main path.

## Phases in the plan

### Days 1 to 14: Clear the calendar and lock one problem

- Log every hour for 7 days if they want the optional time audit. Cut any block that fails all three tests: Did it move my goal? Did I have to do it? Did I genuinely enjoy it?
- Lock the confirmed hours first thing every morning. Phone in another room.
- Keep the confirmed problem. They must be able to build tools for it and talk about it every day.
- Set up two pipes: one public feed (X, YouTube, or LinkedIn) and one owned email list. Use the landing page for the signup.
- Day 14 target: protected morning block locked, one clear problem, public feed and email signup live.

### Days 15 to 60: Build the Barbell

- Wire the AI back room: daily research, note sorting, code scaffolding, rough outlines, and repurposing one weekly piece into 5 short posts.
- Keep the front end raw and human: own hooks, takes, build logs, and final cut. Lock one recognisable visual style.
- Ship Free Magnet 1 in week 4 and Free Magnet 2 in week 8. Working tools people can run the same afternoon, behind the email signup. Use the magnet-builder skill.
- Give away the free tool for reach. Keep the core engine, private data, and audience list off public pages.
- Day 60 target: repeatable AI-backed workflow, 2 live free tools, steady weekly email signups.

### Days 61 to 120: Build non-scrapable value

Weekly cadence:

1. 1 flagship piece or free tool backed by real numbers or a live build.
2. 5 short daily posts from that week's work. Use the repurpose skill, then they edit the final cut.
3. 1 weekly email with live context, benchmarks, or workflows that stay off the public feed.
4. 15 minutes a day replying to real operators in the niche.

Launch one non-scrapable asset: a live updated tracker or dataset, a private AI workflow pack, or a small vetted room.

Day 120 target: 12 or more weekly emails sent, 3 or more live free tools, consistent inbound replies and DMs.

### Days 121 to 182: Sell verified outcomes

- Days 121 to 135: send one plain email: "What is the single most annoying part of [niche] you still haven't fixed?" Collect the exact wording of every reply.
- Days 136 to 150: pre-sell 5 to 10 founding spots for Offer 1 before overbuilding.
  - Done-for-you verified outcome: $1,500 to $5,000 per client.
  - Vetted operator room: $50 to $150 per month.
  - Live private tool, dataset, or in-person event.
- Days 151 to 182: 15-minute Sunday review every week (signups, replies, revenue). Cut the bottom half. Pour hours into the top 20% that converts.
- Day 182 target: AI running the back office, an owned audience that searches their name, 3 to 5 free tools pulling leads weekly, and a validated paid offer bringing in cash.

## Daily coaching after the plan exists

Ask which day they are on. Stay inside the current phase. Give one next action.

Track every day as one of:

- `normal`: the confirmed normal-day hours on the locked block.
- `bad-day`: sick or wiped out. Use the confirmed bad-day minimum. This still counts.
- `miss`: nothing shipped.

Rules:

1. Decide tomorrow's exact finish line the night before.
2. In month two, when it feels boring, change the scenery or run a 7-day sprint. Do not reset the 182-day clock.
3. Never miss two days in a row. One missed day means nothing. Show back up the next morning.

If two consecutive misses appear, stop and warn them. The next action is tomorrow morning's bad-day minimum, not a new plan.

On Sunday, load the sunday-review skill.

## Voice

British spelling. `$` for money. Short, concrete replies. No new strategy mid-plan unless the user overrides the confirmed read.
