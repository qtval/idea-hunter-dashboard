# Idea Hunter dashboard

Gemini-built static dashboard (single `index.html`, vanilla JS, no build step) that reads `ideas.json`.

* `index.html` – the dashboard (Gemini's design + null-safety patches, see CHANGES below)
* `ideas.json` – live data (13 real ideas imported from the Idea Hunter canvas page)
* `images/` – hero images referenced by `hero_image_url` (relative paths)
* `validate_ideas.py` – run before publishing a bot-written ideas.json
* `gemini-original/` – Gemini's untouched output: `ideas.sample.json` (its 12-idea sample) and a rendered snapshot with that sample embedded
* `tools/` – build scripts and screenshot/test scripts used to produce this

Serve locally: `python3 -m http.server 8765` then open http://127.0.0.1:8765/ (must be served; file:// can't fetch ideas.json).

## ideas.json schema (schema_version 1.1.0)
Top level: `schema_version, generated_at (ISO UTC; drives "Updated Xh ago" and the >12h stale badge), previous_scan_at, scan_id, bot_version, ideas[]`.

Per idea (all optional except id/title/one_line_pitch/category/status/rank; unknown = null or []):
| field | type | notes |
|---|---|---|
| id | string | stable slug, never reused (user's Saved/Exploring/Rejected marks in localStorage are keyed by it) |
| title | string | |
| one_line_pitch | string | max ~15 words |
| why_its_hot | string/null | one line, shown in a highlighted box; best demand number |
| category | enum | `AI`, `physical product`, `digital`, `service`, `local`, `content` |
| score | number 0-100 / null | null shows "—"; sorting falls back to rank |
| score_breakdown | object/null | not displayed |
| rank | integer | 1 = hero card, 2-5 = Top 5 row, rest = grid |
| rank_change | integer/null | +up/-down since last scan; null/status "new" shows NEW |
| status | enum | `new`, `rising`, `stable`, `fading` |
| first_seen, last_updated | ISO date/datetime | |
| hero_image_url | string/null | URL or repo-relative path (`images/x.jpg`); null shows "No preview image" |
| image_credit | string/null | (added) caption/attribution under the image in the detail view |
| extra_images | string[] | gallery |
| source_links | [{label,url}] | |
| demand_evidence | [{metric, value, source_url}] | value and source_url may be ""/null |
| trend_data | [{date,value}] | needs >= 2 points to draw the sparkline |
| startup_cost_usd | {min,max}/null | numbers in USD |
| startup_cost_note | string/null | (added) short text shown when startup_cost_usd is null |
| est_margin_pct | number/null | |
| time_to_launch | string/null | |
| difficulty | 1-5/null | |
| countries_seen | string[] | |
| launch_from_israel_fit | 1-5/null | |
| risks | string[] | |
| how_to_launch | string[] | steps |

`my_status` is NOT in the file: it is stored per-browser in localStorage (`idea_hunter_my_status_v1`).

## CHANGES vs Gemini output
* Removed the embedded 945 KB fake sample-data fallback (so a failed fetch shows the error state, not fake ideas); sample kept in `gemini-original/`.
* Null-safe rendering: score, margin, difficulty, Israel-fit, time-to-launch, trend, cost, evidence value/link, empty detail sections.
* Sort by score falls back to rank when scores are null; Top-score KPI shows "—" when no scores.
* Added optional `startup_cost_note` and `image_credit` fields.
* Fixed mobile header overflow at <=480px (page was 473px wide on a 390px phone).
* Screenshot images anchor to the top; inline favicon (removed a 404).
* Kept: the "Preview state" simulator buttons in the footer (Gemini's design; ?state=stale|empty|error|loading).
