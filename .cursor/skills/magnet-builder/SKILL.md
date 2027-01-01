# Magnet builder

Turn 1 piece of advice or a workflow the user already knows into a real, runnable free magnet in one session.

Use this skill in weeks 4 and 8, and whenever they need Free Magnet 1, 2, or 3 behind the email signup.

## Input

Need:

- The workflow, checklist, or piece of advice
- Who it is for
- The same-afternoon job it should finish

If `my-rebuild-plan.md` exists, use the Free Magnet idea already confirmed there unless the user overrides it.

If the advice is vague, ask for the actual steps they use. Do not invent a method they do not practise.

## Choose one format

Pick the smallest format that a stranger can run the same afternoon:

1. Single-file neutral HTML tool: calculator, checklist, scorer, or generator. System fonts. Light and dark if easy. Zero CDN links. Zero tracking.
2. Python 3 standard-library script: one file, clear usage, no pip installs.
3. Shareable AI skill repo: `SKILL.md` plus a short README, ready to drop into Cursor, Claude, or another agent.

Default to HTML when the user is non-technical. Default to a Python script when the job is parsing, scoring, or converting files. Default to a skill when the job is a repeatable AI workflow.

## Build rules

- Ship working files in the workspace, not a plan to build later.
- Keep the core engine, private data, and audience list out of the public download.
- Gate the download or the full file behind the email signup. The public page can show the promise and a sample.
- Use British spelling in user-facing copy. Use `$` for money.
- No external package installs. No API keys required to try the free version.
- Include a 5-line README: what it does, how to run it, what stays private.

## Session output

Deliver:

1. The runnable magnet files
2. A one-paragraph signup-page blurb
3. What stays private
4. The Day 14 or week-4 ship check: can a stranger run this the same afternoon?

If you cannot finish a working version in the session, ship the smallest runnable slice and name the missing piece. Do not hand back only a spec.
