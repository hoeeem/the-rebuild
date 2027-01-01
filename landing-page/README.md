# Free magnet unlock page

Zero-backend unlock page for a free skill zip. One HTML file, one zip, static hosting. No login and no database.

## Two ways to set it up

1. Edit the `SETTINGS` block at the top of `unlock-template.html`, then rename that file to `index.html`.
2. Or open `index.html` in this folder, fill in the builder, and download a ready-to-deploy `index.html`.

Leave a channel field blank to hide that button.

## SETTINGS

- `magnetName`, `tagline`, `accentColor`
- `zipUrl`, for example `./my-skill.zip`
- `setupSteps`: copy-paste instructions shown after unlock
- `requirePostLink`: `true` or `false`
- `timerSeconds`: default `8`
- Channel links: `x`, `youtube`, `telegram`, `substack`

## 5-step static deploy

1. Edit `SETTINGS`, or download `index.html` from the builder.
2. Zip your skill folder with `SKILL.md` inside. Name the zip to match `zipUrl`.
3. Put `index.html` and the zip in the same folder.
4. Drop that folder on Cloudflare Pages, Netlify, or Vercel.
5. Share the public link.

## Unlock flow

1. If `requirePostLink` is true, the visitor pastes an X, Threads, or LinkedIn post URL. The page checks the shape of the URL and stores it in `localStorage`.
2. The visitor opens any configured channel. That click starts the trust timer.
3. When the timer ends, the zip download and setup steps appear. Returning visitors stay unlocked in that browser.

## Trust timer vs real verification

The timer is zero-setup. It works well when you want a light gate for X, YouTube, or Substack.

It is not proof that someone followed or subscribed. A static page always exposes the zip link in the page source. Anyone who reads the HTML can download the file.

If you need strict gating, use a Telegram admin bot that sends the zip only after it verifies channel membership. Keep this page for the simple public unlock.
