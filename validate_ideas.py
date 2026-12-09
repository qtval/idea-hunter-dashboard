#!/usr/bin/env python3
"""Validate ideas.json before (and after) the bot publishes it.

Usage:
  python3 validate_ideas.py [ideas.json] [--strict] [--max-age-hours N]

Errors mean the dashboard could break or show wrong data: exit code 1.
Warnings are quality problems the dashboard also lists under "Feed health": exit code 0,
or 1 with --strict.
--max-age-hours N turns a feed older than N hours into an error (used by the watchdog workflow).

Standard library only. Runs anywhere Python 3.8+ is installed.
"""
import json
import os
import sys
from datetime import datetime, timezone

CATEGORIES = ('AI', 'physical product', 'digital', 'service', 'local', 'content')
STATUSES = ('new', 'rising', 'stable', 'fading')
VERDICTS = ('go', 'maybe', 'skip')
FOUND_BY = ('claude', 'grok', 'valentin')
REQUIRED = ('id', 'title', 'one_line_pitch', 'category', 'status', 'rank')
LIST_FIELDS = ('extra_images', 'source_links', 'demand_evidence', 'trend_data',
               'countries_seen', 'risks', 'how_to_launch')
TAKE_PREFIX = "idea hunter's take:"
BIG_IMAGE_KB = 500


def parse_time(value):
    """ISO date or datetime -> aware datetime, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace('Z', '+00:00')
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_url(value):
    return isinstance(value, str) and value.startswith(('http://', 'https://'))


def verdict_of(idea):
    """Verdict from the explicit field, else from an "Idea Hunter's take: Verdict: ..." line."""
    explicit = str(idea.get('verdict') or '').strip().lower()
    if explicit in VERDICTS:
        return explicit
    for step in idea.get('how_to_launch') or []:
        text = str(step).strip().lower().replace('’', "'")
        if text.startswith(TAKE_PREFIX):
            rest = text[len(TAKE_PREFIX):].strip()
            if rest.startswith('verdict:'):
                word = rest[len('verdict:'):].strip().split(' ')[0].strip('.,;:')
                return word if word in VERDICTS else None
    return None


def validate(data, base_dir, max_age_hours=None, now=None):
    errors, warnings = [], []
    now = now or datetime.now(timezone.utc)

    if not isinstance(data, dict) or not isinstance(data.get('ideas'), list):
        return ['top-level "ideas" array missing'], warnings
    ideas = data['ideas']

    # ---- feed-level timestamps
    generated = parse_time(data.get('generated_at'))
    previous = parse_time(data.get('previous_scan_at'))
    if generated is None:
        warnings.append('generated_at is missing or not an ISO date (the dashboard cannot show feed age)')
    else:
        age_hours = (now - generated).total_seconds() / 3600
        if age_hours < -10 / 60:
            warnings.append(f'generated_at is {-age_hours:.1f}h in the future')
        if max_age_hours is not None and age_hours > max_age_hours:
            errors.append(f'feed is stale: last scan {age_hours:.1f}h ago, limit is {max_age_hours:g}h')
        if previous is not None and previous > generated:
            warnings.append('previous_scan_at is later than generated_at')

    ids, ranks = set(), {}
    label = lambda n, idea: f'idea[{n}] ({idea.get("id") or "no id"})'

    for n, idea in enumerate(ideas):
        if not isinstance(idea, dict):
            errors.append(f'idea[{n}] is not an object')
            continue
        who = label(n, idea)

        # ---- required fields and enums
        for key in REQUIRED:
            if idea.get(key) in (None, ''):
                errors.append(f'{who} missing {key}')
        if idea.get('id') in ids:
            errors.append(f'duplicate id {idea.get("id")}')
        ids.add(idea.get('id'))
        if idea.get('category') not in CATEGORIES:
            errors.append(f'{who} bad category {idea.get("category")!r}')
        if idea.get('status') not in STATUSES:
            errors.append(f'{who} bad status {idea.get("status")!r}')
        rank = idea.get('rank')
        if rank is not None and not (isinstance(rank, int) and not isinstance(rank, bool) and rank >= 1):
            errors.append(f'{who} rank must be a positive integer')
        elif rank is not None:
            ranks.setdefault(rank, []).append(idea.get('id'))

        # ---- numbers
        for key in ('score', 'est_margin_pct'):
            value = idea.get(key)
            if value is not None and not (is_number(value) and 0 <= value <= 100):
                errors.append(f'{who} {key} must be 0-100 or null')
        for key in ('difficulty', 'launch_from_israel_fit'):
            value = idea.get(key)
            if value is not None and not (isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 5):
                errors.append(f'{who} {key} must be 1-5 or null')
        change = idea.get('rank_change')
        if change is not None and not (isinstance(change, int) and not isinstance(change, bool)):
            errors.append(f'{who} rank_change must be an integer or null')
        cost = idea.get('startup_cost_usd')
        if cost is not None and not (isinstance(cost, dict) and is_number(cost.get('min')) and is_number(cost.get('max'))):
            errors.append(f'{who} startup_cost_usd must be null or {{min,max}} numbers')
        elif isinstance(cost, dict) and cost['min'] > cost['max']:
            errors.append(f'{who} startup_cost_usd min is larger than max')

        # ---- arrays and their items
        for key in LIST_FIELDS:
            if not isinstance(idea.get(key, []), list):
                errors.append(f'{who} {key} must be an array')
        links = idea.get('source_links') if isinstance(idea.get('source_links'), list) else []
        for link in links:
            if not (isinstance(link, dict) and is_url(link.get('url'))):
                errors.append(f'{who} source_links entries need a {{label, url}} with an http(s) url')
                break
        evidence = idea.get('demand_evidence') if isinstance(idea.get('demand_evidence'), list) else []
        for item in evidence:
            if not (isinstance(item, dict) and item.get('metric')):
                errors.append(f'{who} demand_evidence entries need a "metric" text')
                break
            if item.get('source_url') not in (None, '') and not is_url(item.get('source_url')):
                errors.append(f'{who} demand_evidence source_url must be an http(s) url or null')
                break
        trend = idea.get('trend_data') if isinstance(idea.get('trend_data'), list) else []
        for point in trend:
            if not (isinstance(point, dict) and is_number(point.get('value'))):
                errors.append(f'{who} trend_data entries need {{date, value}} with a numeric value')
                break

        # ---- optional verdict / take fields
        if idea.get('verdict') not in (None, '') and str(idea.get('verdict')).strip().lower() not in VERDICTS:
            errors.append(f'{who} verdict must be one of {", ".join(VERDICTS)} or null')
        found_by = idea.get('found_by')
        if found_by not in (None, '') and str(found_by).strip().lower() not in FOUND_BY:
            errors.append(f'{who} found_by must be one of {", ".join(FOUND_BY)} or null')
        take = idea.get('take')
        if take is not None and not (isinstance(take, list) and all(isinstance(t, dict) and t.get('text') for t in take)):
            errors.append(f'{who} take must be an array of {{label, text}}')

        # ---- dates
        for key in ('first_seen', 'last_updated'):
            if idea.get(key) not in (None, '') and parse_time(idea.get(key)) is None:
                errors.append(f'{who} {key} is not an ISO date')

        # ---- quality warnings (the dashboard shows these under "Feed health")
        has_source = any(is_url(l.get('url')) for l in links if isinstance(l, dict)) or \
            any(is_url(e.get('source_url')) for e in evidence if isinstance(e, dict))
        if not has_source:
            warnings.append(f'{who} has no source link at all')
        if idea.get('status') == 'new' and isinstance(change, int) and change != 0:
            warnings.append(f'{who} is "new" but has rank_change {change:+d}')
        if verdict_of(idea) is None:
            warnings.append(f'{who} has no Go / Maybe / Skip verdict')
        if not evidence:
            warnings.append(f'{who} has no demand evidence')
        if found_by in (None, ''):
            warnings.append(f'{who} has no found_by (claude, grok or valentin)')

        # ---- local images must exist; big ones slow the page on a phone
        images = [idea.get('hero_image_url')] + [x for x in (idea.get('extra_images') or []) if isinstance(idea.get('extra_images'), list)]
        for image in images:
            if not isinstance(image, str) or not image or is_url(image) or image.startswith('data:'):
                continue
            path = os.path.normpath(os.path.join(base_dir, image))
            if not os.path.isfile(path):
                errors.append(f'{who} image file not found: {image}')
            elif os.path.getsize(path) > BIG_IMAGE_KB * 1024:
                warnings.append(f'{who} image {image} is {os.path.getsize(path) // 1024} KB (over {BIG_IMAGE_KB} KB)')

    # ---- ranks across the feed
    for rank, owners in sorted(ranks.items()):
        if len(owners) > 1:
            warnings.append(f'rank {rank} is used by {len(owners)} ideas: {", ".join(map(str, owners))}')
    if ranks and sorted(ranks) != list(range(1, len(ranks) + 1)) and all(len(o) == 1 for o in ranks.values()):
        warnings.append('ranks are not a continuous 1..N sequence')
    if ideas and all(isinstance(i, dict) and i.get('score') is None for i in ideas):
        warnings.append('no idea has a score yet, so the dashboard orders by rank only')

    return errors, warnings


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    strict = '--strict' in argv
    max_age = None
    if '--max-age-hours' in argv:
        try:
            max_age = float(argv[argv.index('--max-age-hours') + 1])
            args = [a for a in args if a != argv[argv.index('--max-age-hours') + 1]]
        except (IndexError, ValueError):
            print('--max-age-hours needs a number')
            return 2
    path = args[0] if args else 'ideas.json'

    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        print(f'ERROR  cannot read {path}: {exc}')
        return 1

    errors, warnings = validate(data, os.path.dirname(os.path.abspath(path)), max_age)
    in_actions = os.environ.get('GITHUB_ACTIONS') == 'true'
    for message in errors:
        print(f'::error file={path}::{message}' if in_actions else f'ERROR  {message}')
    for message in warnings:
        print(f'::warning file={path}::{message}' if in_actions else f'WARN   {message}')

    count = len(data.get('ideas', [])) if isinstance(data, dict) and isinstance(data.get('ideas'), list) else 0
    verdict = 'FAILED' if errors or (strict and warnings) else 'OK'
    print(f'{verdict}: {count} ideas, {len(errors)} error(s), {len(warnings)} warning(s)')
    return 1 if errors or (strict and warnings) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
