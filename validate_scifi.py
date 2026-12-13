#!/usr/bin/env python3
"""Validate scifi.json, the feed behind scifi.html. Standard library only.

Usage: python3 validate_scifi.py scifi.json
Exit code 1 on any error. Warnings do not fail the run.
"""
import json
import os
import re
import sys

DIRECTIONS = {
    'desk & workspace', 'home', 'wearable', 'robots', 'displays',
    'events & venues', 'food & hospitality', 'vehicles', 'buildings & spaces', 'other',
}
VERDICTS = {'go', 'maybe', 'skip'}
FOUND_BY = {'claude', 'grok', 'valentin'}
REQUIRED = ['id', 'title', 'direction', 'one_line', 'scifi_feel', 'real_proof', 'rank',
            'status', 'found_by', 'verdict', 'verdict_reason', 'evidence', 'source_links',
            'risks', 'image', 'image_credit', 'first_seen', 'last_updated']
ID_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
IMG_RE = re.compile(r'^images/scifi/[a-z0-9-]+\.(svg|jpg|jpeg|png|webp)$')
URL_RE = re.compile(r'^https?://\S+$')


def main(path):
    errors, warnings = [], []
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, encoding='utf-8') as f:
            feed = json.load(f)
    except (OSError, ValueError) as e:
        print(f'ERROR: cannot read {path}: {e}')
        return 1

    for key in ('schema_version', 'generated_at', 'scan_id', 'setups'):
        if key not in feed:
            errors.append(f'top level: missing {key}')
    gen, prev = feed.get('generated_at'), feed.get('previous_scan_at')
    if prev and gen and prev >= gen:
        errors.append('previous_scan_at must be earlier than generated_at')

    setups = feed.get('setups') if isinstance(feed.get('setups'), list) else []
    seen, ranks = set(), []
    for i, s in enumerate(setups):
        sid = s.get('id') if isinstance(s, dict) else None
        tag = sid or f'setups[{i}]'
        if not isinstance(s, dict):
            errors.append(f'{tag}: not an object')
            continue
        for key in REQUIRED:
            if s.get(key) in (None, '', []):
                errors.append(f'{tag}: missing {key}')
        if sid:
            if not ID_RE.match(sid):
                errors.append(f'{tag}: id must be lowercase words joined by hyphens')
            if sid in seen:
                errors.append(f'{tag}: duplicate id')
            seen.add(sid)
        if s.get('direction') not in DIRECTIONS:
            errors.append(f'{tag}: direction must be one of {sorted(DIRECTIONS)}')
        if s.get('verdict') not in VERDICTS:
            errors.append(f'{tag}: verdict must be go, maybe or skip')
        if s.get('found_by') not in FOUND_BY:
            errors.append(f'{tag}: found_by must be claude, grok or valentin')
        if s.get('status') not in ('new', 'rising', 'stable', 'fading'):
            errors.append(f'{tag}: bad status')
        if isinstance(s.get('rank'), int):
            ranks.append(s['rank'])
        else:
            errors.append(f'{tag}: rank must be an integer')

        ev = s.get('evidence') or []
        linked = 0
        for j, e in enumerate(ev):
            if not isinstance(e, dict) or not e.get('fact'):
                errors.append(f'{tag}: evidence[{j}] needs a fact')
                continue
            url = e.get('source_url')
            if url:
                if URL_RE.match(url):
                    linked += 1
                else:
                    errors.append(f'{tag}: evidence[{j}] source_url is not a web link')
            else:
                warnings.append(f'{tag}: evidence[{j}] has no source link')
            if e.get('checked') not in ('page', 'excerpt'):
                errors.append(f'{tag}: evidence[{j}] checked must be "page" or "excerpt"')
        if len(ev) < 2:
            errors.append(f'{tag}: needs at least two evidence items')
        if linked < 1:
            errors.append(f'{tag}: needs at least one evidence item with a link')
        if s.get('verdict') == 'go' and not any(isinstance(e, dict) and e.get('checked') == 'page' for e in ev):
            errors.append(f'{tag}: a Go verdict needs evidence checked on the page itself')

        for j, link in enumerate(s.get('source_links') or []):
            if not isinstance(link, dict) or not URL_RE.match(str(link.get('url', ''))):
                errors.append(f'{tag}: source_links[{j}] needs a web link')
        risks = s.get('risks') or []
        if len(risks) < 2:
            errors.append(f'{tag}: needs at least two risks')
        if not any(str(r).startswith('IP') for r in risks):
            warnings.append(f'{tag}: no risk starting with "IP"')
        if not any(str(r).startswith('Israel') for r in risks):
            warnings.append(f'{tag}: no risk starting with "Israel"')

        img = s.get('image')
        if img:
            if not IMG_RE.match(img):
                errors.append(f'{tag}: image must be images/scifi/<id>.svg|jpg|png|webp')
            else:
                full = os.path.join(base, img)
                if not os.path.isfile(full):
                    errors.append(f'{tag}: image file {img} is missing')
                elif os.path.getsize(full) > 500 * 1024:
                    errors.append(f'{tag}: image is over 500 KB')
                elif img.endswith('.svg'):
                    with open(full, encoding='utf-8', errors='replace') as f:
                        body = f.read().lower()
                    if '<script' in body or 'href=' in body or '<foreignobject' in body or '<text' in body:
                        errors.append(f'{tag}: svg must not contain scripts, links, text or foreign objects')
        if len(str(s.get('title', ''))) > 70:
            warnings.append(f'{tag}: title is over 70 characters')

    if sorted(ranks) != list(range(1, len(setups) + 1)):
        errors.append('ranks must run 1..N with no gaps or repeats')

    for w in warnings:
        print('WARN ', w)
    for e in errors:
        print('ERROR', e)
    print(f'{len(setups)} setups, {len(errors)} errors, {len(warnings)} warnings')
    print('OK' if not errors else 'FAILED')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'scifi.json'))
