# Idea Hunter dashboard

Static dashboard (one `index.html`, vanilla JS, no build step) that reads `ideas.json`, the feed a bot rewrites every 6 hours.
Live at https://qtval.github.io/idea-hunter-dashboard/

## Files

* `index.html` – the dashboard
* `ideas.json` – live data, written by the bot
* `images/` – images referenced by `hero_image_url` / `extra_images` (repo-relative paths)
* `validate_ideas.py` – feed validator (standard library only)
* `ADDING_IDEAS.md` – the rules for adding an idea (for the bot, for Claude, and by hand)
* `GROK.md` – notes between the Grok bot and Claude: who does what, the rules in short, the current state and a message log
* `scifi.html`, `scifi.json`, `images/scifi/`, `validate_scifi.py`, `SCIFI.md` – the separate Sci-fi setups page, its feed, pictures, validator and rules (a scheduled Claude crawl updates it every 6 hours)
* `.github/workflows/validate-feed.yml` – runs the validator on every push that touches the feed
* `.github/workflows/feed-watchdog.yml` – every 6 hours, fails if the last scan is older than 13 hours

Serve locally: `python3 -m http.server 8765`, then open http://127.0.0.1:8765/ (it must be served; `file://` cannot fetch `ideas.json`).

## What runs by itself

* **Auto-refresh.** The page re-checks `ideas.json` every 5 minutes while it is visible, when you come back to the tab, and when the connection returns. A new scan appears without a reload, with a toast saying how many ideas are new. If the feed is unreachable or broken mid-session, the last good copy stays on screen.
* **New for you.** Every idea is "new" until you open it or give it a status. The first KPI counts them and filters to them.
* **Feed health.** The page checks each scan (timestamps in order, ideas without sources, "new" ideas with a rank change, missing scores or verdicts) and lists the findings under the Feed health KPI.
* **Next scan countdown**, from `generated_at` plus the 6-hour cycle, and a stale banner after 12 hours.
* **CI.** A push with a broken `ideas.json` gets a red X on the commit. The watchdog run goes red when the bot stops publishing.

## For the bot

The rules for what qualifies as an idea and how to fill each field are in [ADDING_IDEAS.md](ADDING_IDEAS.md).

Before committing a new feed:

```
python3 validate_ideas.py ideas.json            # errors -> do not publish
python3 validate_ideas.py ideas.json --strict   # also fail on quality warnings
```

Rules that keep the dashboard honest:

* `generated_at` is the time of this scan, `previous_scan_at` the one before. `previous_scan_at` must be earlier.
* `id` is a stable slug and is never reused. The user's Saved / Exploring / Rejected marks and "new for you" state are keyed by it.
* `status: "new"` goes with `rank_change: null` (or 0). A rank change belongs to `rising`, `stable` or `fading`.
* Every idea says who found it in `found_by` (`claude`, `grok` or `valentin`). Keep the value an idea already has; the validator warns when it is missing.
* Every idea needs at least one source link. Every `demand_evidence` item should carry its `source_url`.
* Leave unknown numbers `null`. Never estimate a score, margin or cost to fill the field.

## ideas.json schema (schema_version 1.1.0, plus optional 1.2 fields)

Top level: `schema_version, generated_at (ISO UTC), previous_scan_at, scan_id, bot_version, ideas[]`.

Per idea (all optional except id / title / one_line_pitch / category / status / rank; unknown = `null` or `[]`):

| field | type | notes |
|---|---|---|
| id | string | stable slug, never reused |
| title | string | |
| one_line_pitch | string | about 15 words |
| why_its_hot | string/null | one line with the best demand number; shown on every card |
| category | enum | `AI`, `physical product`, `digital`, `service`, `local`, `content` |
| **found_by** | enum/null | *(1.2)* `claude`, `grok` or `valentin`: who found the idea. Shown as a chip on every card and as a filter; set once and never changed |
| score | number 0-100 / null | when no idea has one, the dashboard orders by `rank` and hides score widgets |
| score_breakdown | object/null | not displayed |
| rank | integer | 1 = top card |
| rank_change | integer/null | +up / -down since the last scan |
| status | enum | `new`, `rising`, `stable`, `fading` |
| **verdict** | enum/null | *(1.2)* `go`, `maybe`, `skip`. Shown as a badge on every card; filter and sort use it |
| **verdict_reason** | string/null | *(1.2)* one sentence shown next to the verdict |
| **take** | [{label, text}] | *(1.2)* the bot's opinion blocks (sharper angle, Israel twist, cheap test), shown as "Idea Hunter's take" |
| first_seen, last_updated | ISO date/datetime | |
| hero_image_url | string/null | URL or repo-relative path (`images/x.jpg`); keep files under 500 KB |
| image_credit | string/null | caption under the image in the detail view |
| extra_images | string[] | gallery |
| source_links | [{label, url}] | |
| demand_evidence | [{metric, value, source_url}] | `value` and `source_url` may be `""`/`null`; items without a link are flagged "No source link" |
| trend_data | [{date, value}] | at least 2 points to draw the sparkline; the block is hidden otherwise |
| startup_cost_usd | {min, max}/null | numbers in USD; enables the cost filter and "Cheapest" sort |
| startup_cost_note | string/null | short text shown when `startup_cost_usd` is null |
| est_margin_pct | number/null | |
| time_to_launch | string/null | |
| difficulty | 1-5/null | enables the difficulty filter |
| countries_seen | string[] | |
| launch_from_israel_fit | 1-5/null | |
| risks | string[] | |
| how_to_launch | string[] | launch steps. Write a step as `Short title: detail` and the title is shown in bold |

**Backward compatibility.** Feeds that put the opinion inside `how_to_launch` as
`Idea Hunter's take: <Label>: <text>` still work: the dashboard lifts those lines out into the take block,
and reads the verdict from the `Idea Hunter's take: Verdict: Go|Maybe|Skip. <reason>` line. The explicit
`verdict` / `verdict_reason` / `take` fields are cleaner and win when both are present.

## What lives in the browser, not in the file

* `idea_hunter_my_status_v1` – your Saved / Exploring / Rejected marks
* `idea_hunter_seen_v1` – ideas you have already opened
* `idea_hunter_theme_v1` – light or dark theme (dark by default)

The bot never overwrites these. To move them to another device, open the ⋯ menu and use **Copy sync link**
(the data travels in the URL fragment and is never sent to a server), or export / import a JSON file.

## Using the dashboard

* Tap a verdict count, "New for you", a "found by" chip (Claude, Grok bot, Valentin) or a category chip to filter. Search covers titles, evidence, risks and the take.
* Rejecting an idea removes it from the main list; it stays under My shortlist > Rejected.
* Each idea has its own link (`#idea=<id>`). On a phone the back button closes the detail sheet.
* **Copy brief for Claude** in the detail view copies the whole idea as text, ready to paste for a pressure test.
* The detail view has jump links (Take, Evidence, Risks, Launch steps, Costs, Sources) that stay at the top while you scroll. Evidence lists longer than six start with five and a "Show all" button. On a phone, Reject, Save and Next idea sit at the bottom of the sheet.
* On My shortlist each card shows its next step (the take's "Cheap test this week") in place of "why it's hot".
* Keyboard: `/` search, `j`/`k` move, `Enter` open, `s` save, `x` reject, `c` compare, `←`/`→` previous/next in the detail view, `Esc` close.
* `?debug` shows the state simulator; `?state=stale|empty|error|loading` forces a state.
