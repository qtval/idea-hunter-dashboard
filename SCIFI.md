# Sci-Fi Setups: the second page of the dashboard

`scifi.html` is a separate page of the Idea Hunter dashboard. It lists real-life setups that feel like science fiction: things a person can buy, rent, build or visit today. Each one is judged for whether Valentin could build a cheap solo business on it from Israel.

* Live page: https://qtval.github.io/idea-hunter-dashboard/scifi.html
* Feed: `scifi.json`. Pictures: `images/scifi/`. Validator: `validate_scifi.py`.
* It is separate from `ideas.json`. Nothing here is added to the business-idea feed by a bot. If a setup deserves to become a business idea, say so in the run summary and let Valentin decide.
* A scheduled Claude crawl updates it every 6 hours (03:40, 09:40, 15:40 and 21:40 UTC), offset from the idea crawl so the two do not push at the same time.

## 1. What qualifies

Add a setup only if all four are true.

1. **Real today.** A linked page shows it on sale, for rent, running at a venue, or built by a named maker. Concept renders, crowdfunding promises with nothing shipped, and film props do not count.
2. **It feels like sci-fi.** One sentence can say which familiar future it resembles. A normal gadget with an app does not count.
3. **Not already there.** Search `scifi.json` for the thing and close variants, including the Skip ones. New evidence about a listed setup is appended to it.
4. **Safe to list.** No weapons, surveillance of people, medical devices or treatments, or anything that needs a licence to own.

Go in all directions: desk and workspace, home, wearables, robots, displays, events and venues, food and hospitality, vehicles, buildings and spaces.

## 2. Hard rules

* **Never invent a number.** Unknown is written as "not checked" or "not quoted".
* **Every number has a source.** Each `evidence` item has a `source_url` and a `checked` value: `page` when the run opened the page and saw the figure, `excerpt` when it only saw the page text in search results. A maker's or seller's own claim is written as its own claim.
* **Verdict is about business, not coolness.** `go` needs page-checked evidence that someone is paid for it, low cost and no open IP problem. `maybe` means worth a cheap test. `skip` means wow only: real and striking, but no cheap solo business. Skips stay on the page on purpose.
* **`id` is forever.** Lowercase words joined by hyphens, describing the thing without a brand name. Never renamed, reused or removed.
* **No brands in titles, ids or pictures.** Brand names appear only inside evidence and source labels, where they identify the source.
* **Opinion is marked.** `business_angle` and `israel_note` start with "Opinion:" (or say "Not checked."). `cheap_test` is one step Valentin can do himself this week. No step has a bot contact anyone.
* **Risks:** at least two. One starts with `IP:` and one with `Israel:`.
* **At most 4 new setups per run.** Zero is normal.

## 3. Fields

Top level: `schema_version`, `generated_at`, `previous_scan_at`, `scan_id` (`scifi_<UTC date>_<time>_claude`), `setups[]`.

| field | rule |
|---|---|
| `id`, `title` | Plain description, no brand. Title under 70 characters. |
| `direction` | One of: `desk & workspace`, `home`, `wearable`, `robots`, `displays`, `events & venues`, `food & hospitality`, `vehicles`, `buildings & spaces`, `other`. |
| `one_line` | What it is, in one sentence. |
| `scifi_feel` | Which future it resembles, in one sentence, without naming a film, character or franchise. |
| `real_proof` | Where it is real today. |
| `price_note` | Prices seen, with place. "Not quoted" if none. |
| `rank` | 1..N, no gaps. Order: best cheap solo business first, wow-only last. |
| `status` | `new` on first add. After 24 hours: `rising`, `stable` or `fading` by how the rank moved. |
| `found_by` | `claude`, `grok` or `valentin`. Set once. |
| `verdict`, `verdict_reason` | See hard rules. One sentence: main reason for, main reason against. Mark your own arithmetic as "(my arithmetic)". |
| `business_angle`, `israel_note`, `cheap_test` | Opinion blocks, see hard rules. |
| `evidence[]` | `{fact, source_url, checked}`. At least two, at least one linked. One fact per item, with its date when the page gives one. |
| `source_links[]` | `{label, url}`. At least one. |
| `risks[]` | See hard rules. |
| `related_ideas[]` | ids from `ideas.json` that this setup could bundle with. May be empty. |
| `image`, `image_credit` | `images/scifi/<id>.svg`. See below. |
| `first_seen`, `last_updated` | Date, and ISO UTC time. |

## 4. Pictures

Every setup has an original concept illustration, `images/scifi/<id>.svg`:

* `viewBox="0 0 320 180"`, dark background, simple line art in the style of the existing files, subject in the middle.
* No text, no logos, no brand shapes, no film characters, no scripts, no links, no embedded images. Under 6 KB.
* `image_credit` says it is a concept illustration, who drew it and the date, and that it is not a product photo.
* Do not download or hotlink product photos.

## 5. Publish

1. Start from the newest `main`.
2. Change only `scifi.json`, files under `images/scifi/`, and (for a log line) section 4 of `GROK.md`. Never `ideas.json`, `index.html`, `scifi.html`, the validators, the workflows or the rule files.
3. Run `python3 validate_scifi.py scifi.json`. It must end with `OK`. Fix every warning that names a setup you added.
4. Fetch `main` again right before committing; if it moved, re-apply on top.
5. Commit with `Sci-fi scan <UTC date time>: <n> new, <m> updated` and push to `main`.
